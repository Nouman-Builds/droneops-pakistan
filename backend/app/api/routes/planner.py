from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, require_roles
from app.db.session import get_db
from app.models.core import Role, User
from app.schemas.planner import (
    PlanRequest, ReorderRequest, WaypointCreate, WaypointOut, WaypointUpdate,
)
from app.services import access_service, planner_service
from app.services.mission_service import MissionError

router = APIRouter(tags=["mission planner"])
WRITE = require_roles(Role.ADMIN, Role.PLANNER)

def _raise(exc):
    code = status.HTTP_404_NOT_FOUND if "not found" in str(exc) else status.HTTP_409_CONFLICT
    raise HTTPException(code, str(exc))

@router.get("/missions/{mission_id}/waypoints", response_model=list[WaypointOut])
def list_waypoints(mission_id: int, db: Session = Depends(get_db),
                   _: User = Depends(get_current_user)):
    try:
        return planner_service.list_waypoints(db, mission_id)
    except MissionError as exc:
        _raise(exc)

@router.post("/missions/{mission_id}/waypoints", response_model=WaypointOut,
             status_code=status.HTTP_201_CREATED)
def add_waypoint(mission_id: int, data: WaypointCreate, db: Session = Depends(get_db),
                 actor: User = Depends(WRITE)):
    try:
        return planner_service.add_waypoint(
            db, mission_id, data.name, data.latitude, data.longitude, actor)
    except MissionError as exc:
        _raise(exc)

@router.patch("/missions/{mission_id}/waypoints/{waypoint_id}", response_model=WaypointOut)
def update_waypoint(mission_id: int, waypoint_id: int, data: WaypointUpdate,
                    db: Session = Depends(get_db), actor: User = Depends(WRITE)):
    try:
        return planner_service.update_waypoint(
            db, mission_id, waypoint_id, data.model_dump(exclude_unset=True), actor)
    except MissionError as exc:
        _raise(exc)

@router.delete("/missions/{mission_id}/waypoints/{waypoint_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_waypoint(mission_id: int, waypoint_id: int, db: Session = Depends(get_db),
                    actor: User = Depends(get_current_user)):
    try:
        grant = access_service.require_delete(db, actor, "waypoint", waypoint_id)
    except access_service.AccessError as exc:
        raise HTTPException(status.HTTP_403_FORBIDDEN, str(exc))
    try:
        planner_service.delete_waypoint(db, mission_id, waypoint_id, actor)
    except MissionError as exc:
        _raise(exc)
    access_service.consume_grant(db, actor, grant)

@router.put("/missions/{mission_id}/waypoints/order", response_model=list[WaypointOut])
def reorder_waypoints(mission_id: int, data: ReorderRequest, db: Session = Depends(get_db),
                      actor: User = Depends(WRITE)):
    try:
        return planner_service.reorder_waypoints(db, mission_id, data.ordered_ids, actor)
    except MissionError as exc:
        _raise(exc)

@router.post("/missions/{mission_id}/plan")
def calculate_plan(mission_id: int, data: PlanRequest, db: Session = Depends(get_db),
                   _: User = Depends(get_current_user)):
    try:
        return planner_service.calculate_plan(
            db, mission_id, data.drone_id, data.return_to_start)
    except MissionError as exc:
        _raise(exc)
