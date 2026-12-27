from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, require_roles
from app.db.session import get_db
from app.models.core import Role, User
from app.schemas.access import AccessRequestCreate, AccessRequestOut
from app.services import access_service

router = APIRouter(tags=["access requests"])


def _raise(exc):
    text = str(exc)
    code = (status.HTTP_404_NOT_FOUND if "not found" in text
            else status.HTTP_409_CONFLICT)
    raise HTTPException(code, text)


@router.get("/access-requests", response_model=list[AccessRequestOut])
def list_access_requests(db: Session = Depends(get_db),
                         actor: User = Depends(get_current_user)):
    return [access_service.to_out(r) for r in access_service.list_requests(db, actor)]


@router.post("/access-requests", response_model=AccessRequestOut,
             status_code=status.HTTP_201_CREATED)
def create_access_request(data: AccessRequestCreate, db: Session = Depends(get_db),
                          actor: User = Depends(require_roles(Role.PLANNER, Role.OPERATOR))):
    try:
        req = access_service.create_request(
            db, actor, data.resource_type, data.resource_id, data.reason)
        return access_service.to_out(req)
    except access_service.AccessError as exc:
        _raise(exc)


@router.post("/access-requests/{request_id}/approve", response_model=AccessRequestOut)
def approve_access_request(request_id: int, db: Session = Depends(get_db),
                           actor: User = Depends(require_roles(Role.ADMIN))):
    try:
        return access_service.to_out(access_service.decide(db, actor, request_id, True))
    except access_service.AccessError as exc:
        _raise(exc)


@router.post("/access-requests/{request_id}/deny", response_model=AccessRequestOut)
def deny_access_request(request_id: int, db: Session = Depends(get_db),
                        actor: User = Depends(require_roles(Role.ADMIN))):
    try:
        return access_service.to_out(access_service.decide(db, actor, request_id, False))
    except access_service.AccessError as exc:
        _raise(exc)
