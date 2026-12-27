from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, require_roles
from app.db.session import get_db
from app.models.core import AuditLog, Role, User
from app.schemas.auth import (
    ForgotPasswordRequest, LoginRequest, MessageOut, RegisterRequest,
    ResetPasswordRequest, TokenOut, UserCreate, UserOut, UserUpdate,
)
from app.services import auth_service

router = APIRouter(tags=["auth & users"])

@router.post("/auth/login", response_model=TokenOut)
def login(data: LoginRequest, db: Session = Depends(get_db)):
    try:
        user, token = auth_service.authenticate(db, data.email, data.password)
    except auth_service.AuthError as exc:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, str(exc))
    return TokenOut(access_token=token, user=UserOut.model_validate(user))

@router.post("/auth/register", response_model=TokenOut, status_code=status.HTTP_201_CREATED)
def register(data: RegisterRequest, db: Session = Depends(get_db)):
    try:
        user = auth_service.register(db, data.name, data.email, data.password)
        _, token = auth_service.authenticate(db, data.email, data.password)
    except auth_service.AuthError as exc:
        raise HTTPException(status.HTTP_409_CONFLICT, str(exc))
    return TokenOut(access_token=token, user=user)

@router.post("/auth/forgot-password", response_model=MessageOut)
def forgot_password(data: ForgotPasswordRequest, db: Session = Depends(get_db)):
    auth_service.request_password_reset(db, data.email)
    return MessageOut(message="If this email has an account, a reset code has been sent.")

@router.post("/auth/reset-password", response_model=MessageOut)
def reset_password(data: ResetPasswordRequest, db: Session = Depends(get_db)):
    try:
        auth_service.reset_password(db, data.email, data.code, data.new_password)
    except auth_service.AuthError as exc:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, str(exc))
    return MessageOut(message="Password updated. Sign in with your new password.")

@router.get("/auth/me", response_model=UserOut)
def me(user: User = Depends(get_current_user)):
    return user

@router.get("/users/directory", response_model=list[UserOut])
def user_directory(
    db: Session = Depends(get_db),
    _: User = Depends(require_roles(Role.ADMIN, Role.PLANNER)),
):
    """User directory."""
    return db.query(User).filter(User.is_active.is_(True)).order_by(User.id).all()

@router.get("/users", response_model=list[UserOut])
def list_users(
    db: Session = Depends(get_db),
    _: User = Depends(require_roles(Role.ADMIN)),
):
    return db.query(User).order_by(User.id).all()

@router.post("/users", response_model=UserOut, status_code=status.HTTP_201_CREATED)
def create_user(
    data: UserCreate,
    db: Session = Depends(get_db),
    actor: User = Depends(require_roles(Role.ADMIN)),
):
    try:
        return auth_service.create_user(db, data, actor=actor)
    except auth_service.AuthError as exc:
        raise HTTPException(status.HTTP_409_CONFLICT, str(exc))

@router.patch("/users/{user_id}", response_model=UserOut)
def update_user(
    user_id: int,
    data: UserUpdate,
    db: Session = Depends(get_db),
    actor: User = Depends(require_roles(Role.ADMIN)),
):
    user = db.get(User, user_id)
    if user is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "User not found")
    for field, value in data.model_dump(exclude_unset=True).items():
        setattr(user, field, value)
    db.add(AuditLog(user_id=actor.id, action="user.update", entity="users",
                    entity_id=user.id, details=str(data.model_dump(exclude_unset=True))))
    db.commit()
    db.refresh(user)
    return user
