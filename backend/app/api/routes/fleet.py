from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, require_roles
from app.db.session import get_db
from app.models.core import DroneStatus, Role, User
from app.schemas.fleet import (
    DroneCreate, DroneOut, DroneUpdate, MaintenanceCreate, MaintenanceOut,
)
from app.services import access_service, fleet_service

router = APIRouter(tags=["fleet"])

def _raise(exc: fleet_service.FleetError):
    code = status.HTTP_404_NOT_FOUND if "not found" in str(exc) else status.HTTP_409_CONFLICT
    raise HTTPException(code, str(exc))

@router.get("/drones", response_model=list[DroneOut])
def list_drones(
    search: str = Query(default=""),
    status_filter: DroneStatus | None = Query(default=None, alias="status"),
    include_inactive: bool = Query(default=False),
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
):
    return fleet_service.list_drones(db, search, status_filter, include_inactive)

@router.post("/drones", response_model=DroneOut, status_code=status.HTTP_201_CREATED)
def create_drone(data: DroneCreate, db: Session = Depends(get_db),
                 actor: User = Depends(require_roles(Role.ADMIN))):
    try:
        return fleet_service.create_drone(db, data, actor)
    except fleet_service.FleetError as exc:
        _raise(exc)

@router.get("/drones/{drone_id}", response_model=DroneOut)
def get_drone(drone_id: int, db: Session = Depends(get_db),
              _: User = Depends(get_current_user)):
    try:
        return fleet_service.get_drone(db, drone_id)
    except fleet_service.FleetError as exc:
        _raise(exc)

@router.patch("/drones/{drone_id}", response_model=DroneOut)
def update_drone(drone_id: int, data: DroneUpdate, db: Session = Depends(get_db),
                 actor: User = Depends(require_roles(Role.ADMIN))):
    try:
        return fleet_service.update_drone(db, drone_id, data, actor)
    except fleet_service.FleetError as exc:
        _raise(exc)

@router.delete("/drones/{drone_id}", response_model=DroneOut)
def deactivate_drone(drone_id: int, db: Session = Depends(get_db),
                     actor: User = Depends(get_current_user)):
    """Soft delete."""
    try:
        grant = access_service.require_delete(db, actor, "drone", drone_id)
    except access_service.AccessError as exc:
        raise HTTPException(status.HTTP_403_FORBIDDEN, str(exc))
    try:
        result = fleet_service.deactivate_drone(db, drone_id, actor)
    except fleet_service.FleetError as exc:
        _raise(exc)
    access_service.consume_grant(db, actor, grant)
    return result

@router.get("/drones/{drone_id}/maintenance", response_model=list[MaintenanceOut])
def list_maintenance(drone_id: int, db: Session = Depends(get_db),
                     _: User = Depends(get_current_user)):
    try:
        return fleet_service.list_maintenance(db, drone_id)
    except fleet_service.FleetError as exc:
        _raise(exc)

@router.post("/drones/{drone_id}/maintenance", response_model=MaintenanceOut,
             status_code=status.HTTP_201_CREATED)
def add_maintenance(drone_id: int, data: MaintenanceCreate, db: Session = Depends(get_db),
                    actor: User = Depends(require_roles(Role.ADMIN))):
    try:
        return fleet_service.add_maintenance(db, drone_id, data, actor)
    except fleet_service.FleetError as exc:
        _raise(exc)
