from sqlalchemy.orm import Session

from app.core.security import create_access_token, hash_password, verify_password
from app.models.core import AuditLog, User
from app.schemas.auth import UserCreate

class AuthError(Exception):
    pass

def create_user(db: Session, data: UserCreate, actor: User | None = None) -> User:
    if db.query(User).filter(User.email == data.email.lower()).first():
        raise AuthError("A user with this email already exists")
    user = User(
        name=data.name,
        email=data.email.lower(),
        password_hash=hash_password(data.password),
        role=data.role,
    )
    db.add(user)
    db.flush()
    db.add(AuditLog(user_id=actor.id if actor else user.id, action="user.create",
                    entity="users", entity_id=user.id,
                    details=f"Created user {user.email} with role {user.role.value}"))
    db.commit()
    db.refresh(user)
    return user

def authenticate(db: Session, email: str, password: str) -> tuple[User, str]:
    user = db.query(User).filter(User.email == email.lower()).first()
    if user is None or not user.is_active or not verify_password(password, user.password_hash):
        raise AuthError("Invalid email or password")
    token = create_access_token(str(user.id), user.role.value)
    db.add(AuditLog(user_id=user.id, action="auth.login", entity="users", entity_id=user.id))
    db.commit()
    return user, token

# Account self-service
import secrets
from datetime import datetime, timedelta

from app.core.security import hash_password as _hash
from app.models.core import PasswordResetCode, Role
from app.services import email_service

DUMMY_DOMAIN = "@droneops.pk"

def register(db: Session, name: str, email: str, password: str) -> User:
    return create_user(db, UserCreate(name=name, email=email, password=password, role=Role.OPERATOR))

def request_password_reset(db: Session, email: str) -> None:
    email = email.lower()
    if email.endswith(DUMMY_DOMAIN):
        return
    user = db.query(User).filter(User.email == email, User.is_active.is_(True)).first()
    if user is None:
        return
    hour_ago = datetime.utcnow() - timedelta(hours=1)
    recent = db.query(PasswordResetCode).filter(
        PasswordResetCode.user_id == user.id,
        PasswordResetCode.created_at >= hour_ago,
    ).count()
    if recent >= 3:
        return
    code = f"{secrets.randbelow(1_000_000):06d}"
    db.add(PasswordResetCode(
        user_id=user.id,
        code_hash=_hash(code),
        expires_at=datetime.utcnow() + timedelta(minutes=15),
    ))
    db.add(AuditLog(user_id=user.id, action="auth.reset_request", entity="users", entity_id=user.id))
    db.commit()
    email_service.send_email(
        user.email,
        "DroneOps Pakistan password reset code",
        f"Hello {user.name},\n\nYour DroneOps Pakistan password reset code is: {code}\n\n"
        "It expires in 15 minutes. If you did not request this, ignore this email.\n",
    )

def reset_password(db: Session, email: str, code: str, new_password: str) -> None:
    user = db.query(User).filter(User.email == email.lower()).first()
    if user is None:
        raise AuthError("Invalid or expired reset code")
    record = (
        db.query(PasswordResetCode)
        .filter(PasswordResetCode.user_id == user.id, PasswordResetCode.used_at.is_(None))
        .order_by(PasswordResetCode.id.desc())
        .first()
    )
    if record is None or record.expires_at < datetime.utcnow() or record.attempts >= 5:
        raise AuthError("Invalid or expired reset code")
    if not verify_password(code, record.code_hash):
        record.attempts += 1
        db.commit()
        raise AuthError("Invalid or expired reset code")
    user.password_hash = _hash(new_password)
    record.used_at = datetime.utcnow()
    db.query(PasswordResetCode).filter(
        PasswordResetCode.user_id == user.id, PasswordResetCode.used_at.is_(None)
    ).update({"used_at": datetime.utcnow()})
    db.add(AuditLog(user_id=user.id, action="auth.reset", entity="users", entity_id=user.id))
    db.commit()
