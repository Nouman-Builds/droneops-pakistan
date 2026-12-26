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
