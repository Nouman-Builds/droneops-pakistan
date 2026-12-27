from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, require_roles
from app.db.session import get_db
from app.models.core import Role, User
from app.schemas.scenarios import (
    LocationCreate, LocationOut, LocationUpdate, ParametersIn,
    ScenarioCreate, ScenarioOut, ScenarioUpdate,
)
from app.services import access_service, scenario_service

router = APIRouter(tags=["scenario lab"])
WRITE = require_roles(Role.ADMIN, Role.PLANNER)

def _raise(exc: scenario_service.ScenarioError):
    code = (status.HTTP_404_NOT_FOUND if "not found" in str(exc)
            else status.HTTP_409_CONFLICT)
    raise HTTPException(code, str(exc))

@router.get("/scenarios", response_model=list[ScenarioOut])
def list_scenarios(search: str = Query(default=""), db: Session = Depends(get_db),
                   _: User = Depends(get_current_user)):
    return scenario_service.list_scenarios(db, search)

@router.post("/scenarios", response_model=ScenarioOut,
             status_code=status.HTTP_201_CREATED)
def create_scenario(data: ScenarioCreate, db: Session = Depends(get_db),
                    actor: User = Depends(WRITE)):
    return scenario_service.create_scenario(db, data, actor)

@router.get("/scenarios/{scenario_id}", response_model=ScenarioOut)
def get_scenario(scenario_id: int, db: Session = Depends(get_db),
                 _: User = Depends(get_current_user)):
    try:
        return scenario_service.scenario_out(
            db, scenario_service.get_scenario(db, scenario_id))
    except scenario_service.ScenarioError as exc:
        _raise(exc)

@router.patch("/scenarios/{scenario_id}", response_model=ScenarioOut)
def update_scenario(scenario_id: int, data: ScenarioUpdate,
                    db: Session = Depends(get_db), actor: User = Depends(WRITE)):
    try:
        return scenario_service.update_scenario(
            db, scenario_id, data.model_dump(exclude_unset=True), actor)
    except scenario_service.ScenarioError as exc:
        _raise(exc)

@router.delete("/scenarios/{scenario_id}")
def delete_scenario(scenario_id: int, db: Session = Depends(get_db),
                    actor: User = Depends(get_current_user)):
    try:
        grant = access_service.require_delete(db, actor, "scenario", scenario_id)
    except access_service.AccessError as exc:
        raise HTTPException(status.HTTP_403_FORBIDDEN, str(exc))
    try:
        result = scenario_service.delete_scenario(db, scenario_id, actor)
    except scenario_service.ScenarioError as exc:
        _raise(exc)
    access_service.consume_grant(db, actor, grant)
    return result

@router.get("/scenarios/{scenario_id}/locations", response_model=list[LocationOut])
def list_locations(scenario_id: int, db: Session = Depends(get_db),
                   _: User = Depends(get_current_user)):
    try:
        return scenario_service.list_locations(db, scenario_id)
    except scenario_service.ScenarioError as exc:
        _raise(exc)

@router.post("/scenarios/{scenario_id}/locations", response_model=LocationOut,
             status_code=status.HTTP_201_CREATED)
def add_location(scenario_id: int, data: LocationCreate,
                 db: Session = Depends(get_db), actor: User = Depends(WRITE)):
    try:
        return scenario_service.add_location(db, scenario_id, data, actor)
    except scenario_service.ScenarioError as exc:
        _raise(exc)

@router.patch("/scenarios/{scenario_id}/locations/{location_id}",
              response_model=LocationOut)
def update_location(scenario_id: int, location_id: int, data: LocationUpdate,
                    db: Session = Depends(get_db), actor: User = Depends(WRITE)):
    try:
        return scenario_service.update_location(
            db, scenario_id, location_id, data.model_dump(exclude_unset=True), actor)
    except scenario_service.ScenarioError as exc:
        _raise(exc)

@router.delete("/scenarios/{scenario_id}/locations/{location_id}")
def delete_location(scenario_id: int, location_id: int,
                    db: Session = Depends(get_db),
                    actor: User = Depends(get_current_user)):
    try:
        grant = access_service.require_delete(db, actor, "scenario_location", location_id)
    except access_service.AccessError as exc:
        raise HTTPException(status.HTTP_403_FORBIDDEN, str(exc))
    try:
        result = scenario_service.delete_location(db, scenario_id, location_id, actor)
    except scenario_service.ScenarioError as exc:
        _raise(exc)
    access_service.consume_grant(db, actor, grant)
    return result

@router.get("/scenarios/{scenario_id}/parameters")
def get_parameters(scenario_id: int, db: Session = Depends(get_db),
                   _: User = Depends(get_current_user)):
    try:
        return scenario_service.get_parameters(db, scenario_id)
    except scenario_service.ScenarioError as exc:
        _raise(exc)

@router.put("/scenarios/{scenario_id}/parameters")
def set_parameters(scenario_id: int, data: ParametersIn,
                   db: Session = Depends(get_db), actor: User = Depends(WRITE)):
    try:
        return scenario_service.set_parameters(db, scenario_id, data, actor)
    except scenario_service.ScenarioError as exc:
        _raise(exc)

@router.post("/scenarios/{scenario_id}/analyze")
def analyze(scenario_id: int, db: Session = Depends(get_db),
            actor: User = Depends(WRITE)):
    """Run scenario."""
    try:
        return scenario_service.analyze_scenario(db, scenario_id, actor)
    except scenario_service.ScenarioError as exc:
        _raise(exc)

@router.get("/scenarios/{scenario_id}/results")
def list_results(scenario_id: int, db: Session = Depends(get_db),
                 _: User = Depends(get_current_user)):
    try:
        return scenario_service.list_results(db, scenario_id)
    except scenario_service.ScenarioError as exc:
        _raise(exc)
