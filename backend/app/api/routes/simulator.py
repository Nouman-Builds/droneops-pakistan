from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, require_roles
from app.db.session import get_db
from app.models.core import Role, User
from app.schemas.simulator import (
    SimulationAbortRequest, SimulationCompleteRequest,
    SimulationProgressRequest, SimulationStartRequest,
)
from app.services import simulator_service
from app.services.mission_service import MissionError

router = APIRouter(tags=["simulator"])
CONTROL = require_roles(Role.ADMIN, Role.PLANNER, Role.OPERATOR)

def _raise(exc):
    code = status.HTTP_404_NOT_FOUND if "not found" in str(exc) else status.HTTP_409_CONFLICT
    raise HTTPException(code, str(exc))

@router.get("/missions/{mission_id}/simulation")
def get_simulation(mission_id: int, db: Session = Depends(get_db),
                   _: User = Depends(get_current_user)):
    try:
        return simulator_service.get_simulation(db, mission_id)
    except MissionError as exc:
        _raise(exc)

@router.post("/missions/{mission_id}/simulation/start")
def start_simulation(mission_id: int, data: SimulationStartRequest,
                     db: Session = Depends(get_db), actor: User = Depends(CONTROL)):
    try:
        return simulator_service.start_simulation(
            db, mission_id, data.return_to_start, actor)
    except MissionError as exc:
        _raise(exc)

@router.post("/missions/{mission_id}/simulation/progress")
def report_progress(mission_id: int, data: SimulationProgressRequest,
                    db: Session = Depends(get_db), actor: User = Depends(CONTROL)):
    try:
        return simulator_service.report_progress(
            db, mission_id, data.progress_percent, data.current_waypoint_index,
            data.battery_remaining_percent, actor)
    except MissionError as exc:
        _raise(exc)

@router.post("/missions/{mission_id}/simulation/pause")
def pause_simulation(mission_id: int, db: Session = Depends(get_db),
                     actor: User = Depends(CONTROL)):
    try:
        return simulator_service.pause_simulation(db, mission_id, actor)
    except MissionError as exc:
        _raise(exc)

@router.post("/missions/{mission_id}/simulation/resume")
def resume_simulation(mission_id: int, db: Session = Depends(get_db),
                      actor: User = Depends(CONTROL)):
    try:
        return simulator_service.resume_simulation(db, mission_id, actor)
    except MissionError as exc:
        _raise(exc)

@router.post("/missions/{mission_id}/simulation/complete")
def complete_simulation(mission_id: int, data: SimulationCompleteRequest,
                        db: Session = Depends(get_db), actor: User = Depends(CONTROL)):
    try:
        return simulator_service.complete_simulation(
            db, mission_id, data.battery_remaining_percent, actor)
    except MissionError as exc:
        _raise(exc)

@router.post("/missions/{mission_id}/simulation/abort")
def abort_simulation(mission_id: int, data: SimulationAbortRequest,
                     db: Session = Depends(get_db), actor: User = Depends(CONTROL)):
    try:
        return simulator_service.abort_simulation(
            db, mission_id, data.battery_remaining_percent, data.reason, actor)
    except MissionError as exc:
        _raise(exc)
