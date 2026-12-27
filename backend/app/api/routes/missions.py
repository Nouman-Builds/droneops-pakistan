from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, require_roles
from app.db.session import get_db
from app.models.core import MISSION_TRANSITIONS, MissionStatus, Role, User
from app.schemas.missions import (
    AssignRequest, MissionCreate, MissionOut, MissionUpdate, TransitionRequest,
)
from app.services import mission_service

router = APIRouter(tags=["missions"])
WRITE = require_roles(Role.ADMIN, Role.PLANNER)

def _raise(exc):
    code = status.HTTP_404_NOT_FOUND if "not found" in str(exc) else status.HTTP_409_CONFLICT
    raise HTTPException(code, str(exc))

@router.get("/missions", response_model=list[MissionOut])
def list_missions(search: str = Query(default=""),
                  status_filter: MissionStatus | None = Query(default=None, alias="status"),
                  category: str | None = Query(default=None),
                  db: Session = Depends(get_db), _: User = Depends(get_current_user)):
    return mission_service.list_missions(db, search, status_filter, category)

@router.post("/missions", response_model=MissionOut, status_code=status.HTTP_201_CREATED)
def create_mission(data: MissionCreate, db: Session = Depends(get_db),
                   actor: User = Depends(WRITE)):
    try:
        mission = mission_service.create_mission(db, data, actor)
        return mission_service.to_out(db, mission)
    except mission_service.MissionError as exc:
        _raise(exc)

@router.get("/missions/{mission_id}", response_model=MissionOut)
def get_mission(mission_id: int, db: Session = Depends(get_db),
                _: User = Depends(get_current_user)):
    try:
        return mission_service.to_out(db, mission_service.get_mission(db, mission_id))
    except mission_service.MissionError as exc:
        _raise(exc)

@router.patch("/missions/{mission_id}", response_model=MissionOut)
def update_mission(mission_id: int, data: MissionUpdate, db: Session = Depends(get_db),
                   actor: User = Depends(WRITE)):
    try:
        mission = mission_service.update_mission(db, mission_id, data, actor)
        return mission_service.to_out(db, mission)
    except mission_service.MissionError as exc:
        _raise(exc)

@router.post("/missions/{mission_id}/duplicate", response_model=MissionOut,
             status_code=status.HTTP_201_CREATED)
def duplicate_mission(mission_id: int, db: Session = Depends(get_db),
                      actor: User = Depends(WRITE)):
    try:
        mission = mission_service.duplicate_mission(db, mission_id, actor)
        return mission_service.to_out(db, mission)
    except mission_service.MissionError as exc:
        _raise(exc)

@router.post("/missions/{mission_id}/assign", response_model=MissionOut)
def assign_drone(mission_id: int, data: AssignRequest, db: Session = Depends(get_db),
                 actor: User = Depends(WRITE)):
    try:
        mission = mission_service.assign_drone(
            db, mission_id, data.drone_id, data.operator_id, actor)
        return mission_service.to_out(db, mission)
    except mission_service.MissionError as exc:
        _raise(exc)

PLAN_TRANSITIONS = {MissionStatus.VALIDATED, MissionStatus.SCHEDULED,
                    MissionStatus.CANCELLED}
OPERATE_TRANSITIONS = {MissionStatus.RUNNING, MissionStatus.COMPLETED,
                       MissionStatus.FAILED}

@router.post("/missions/{mission_id}/transition", response_model=MissionOut)
def transition(mission_id: int, data: TransitionRequest, db: Session = Depends(get_db),
               actor: User = Depends(get_current_user)):
    # Invalid transition first.
    try:
        current = mission_service.get_mission(db, mission_id)
    except mission_service.MissionError as exc:
        _raise(exc)
    if data.to_status in MISSION_TRANSITIONS.get(current.status, set()):
        allowed = ({Role.ADMIN, Role.PLANNER} if data.to_status in PLAN_TRANSITIONS
                   else {Role.ADMIN, Role.OPERATOR})
        if actor.role not in allowed:
            kind = "Planning" if data.to_status in PLAN_TRANSITIONS else "Operating"
            raise HTTPException(
                status.HTTP_403_FORBIDDEN,
                f"{kind} transitions are not allowed for role '{actor.role.value}'")
    try:
        mission = mission_service.transition(db, mission_id, data.to_status, actor)
        return mission_service.to_out(db, mission)
    except mission_service.MissionError as exc:
        _raise(exc)

@router.get("/missions/{mission_id}/events")
def list_events(mission_id: int, db: Session = Depends(get_db),
                _: User = Depends(get_current_user)):
    try:
        events = mission_service.list_events(db, mission_id)
        return [{"id": e.id, "event_type": e.event_type, "message": e.message,
                 "created_at": e.created_at} for e in events]
    except mission_service.MissionError as exc:
        _raise(exc)
