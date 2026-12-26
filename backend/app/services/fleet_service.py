from sqlalchemy import or_
from sqlalchemy.orm import Session

from app.models.core import AuditLog, Drone, DroneStatus, MaintenanceRecord, User
from app.schemas.fleet import DroneCreate, DroneUpdate, MaintenanceCreate

class FleetError(Exception):
    pass

def list_drones(db: Session, search: str = "", status: DroneStatus | None = None,
                include_inactive: bool = False) -> list[Drone]:
    q = db.query(Drone)
    if not include_inactive:
        q = q.filter(Drone.is_active.is_(True))
    if status:
        q = q.filter(Drone.status == status)
    if search:
        like = f"%{search}%"
        q = q.filter(or_(Drone.code.ilike(like), Drone.name.ilike(like), Drone.model.ilike(like)))
    return q.order_by(Drone.code).all()

def get_drone(db: Session, drone_id: int) -> Drone:
    drone = db.get(Drone, drone_id)
    if drone is None:
        raise FleetError("Drone not found")
    return drone

def create_drone(db: Session, data: DroneCreate, actor: User) -> Drone:
    if db.query(Drone).filter(Drone.code == data.code.upper()).first():
        raise FleetError(f"A drone with code {data.code.upper()} already exists")
    drone = Drone(**{**data.model_dump(), "code": data.code.upper()})
    db.add(drone)
    db.flush()
    db.add(AuditLog(user_id=actor.id, action="drone.create", entity="drones",
                    entity_id=drone.id, details=f"Created {drone.code} {drone.name}"))
    db.commit()
    db.refresh(drone)
    return drone

def update_drone(db: Session, drone_id: int, data: DroneUpdate, actor: User) -> Drone:
    drone = get_drone(db, drone_id)
    changes = data.model_dump(exclude_unset=True)
    for field, value in changes.items():
        setattr(drone, field, value)
    db.add(AuditLog(user_id=actor.id, action="drone.update", entity="drones",
                    entity_id=drone.id, details=str(changes)))
    db.commit()
    db.refresh(drone)
    return drone

def deactivate_drone(db: Session, drone_id: int, actor: User) -> Drone:
    drone = get_drone(db, drone_id)
    drone.is_active = False
    drone.status = DroneStatus.INACTIVE
    db.add(AuditLog(user_id=actor.id, action="drone.deactivate", entity="drones",
                    entity_id=drone.id, details=f"Deactivated {drone.code}"))
    db.commit()
    db.refresh(drone)
    return drone

def add_maintenance(db: Session, drone_id: int, data: MaintenanceCreate, actor: User) -> MaintenanceRecord:
    drone = get_drone(db, drone_id)
    record = MaintenanceRecord(drone_id=drone.id, description=data.description,
                               next_due_at=data.next_due_at)
    db.add(record)
    db.flush()
    drone.last_maintenance_date = record.performed_at
    db.add(AuditLog(user_id=actor.id, action="drone.maintenance", entity="drones",
                    entity_id=drone.id, details=data.description))
    db.commit()
    db.refresh(record)
    return record

def list_maintenance(db: Session, drone_id: int) -> list[MaintenanceRecord]:
    get_drone(db, drone_id)
    return (db.query(MaintenanceRecord)
            .filter(MaintenanceRecord.drone_id == drone_id)
            .order_by(MaintenanceRecord.performed_at.desc()).all())
