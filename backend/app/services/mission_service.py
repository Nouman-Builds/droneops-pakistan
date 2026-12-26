from sqlalchemy import or_
from sqlalchemy.orm import Session

from app.models.core import (
    MISSION_TRANSITIONS, AuditLog, Drone, DroneStatus, Mission,
    MissionAssignment, MissionEvent, MissionStatus, Role, User,
)
from app.schemas.missions import MissionCreate, MissionUpdate

class MissionError(Exception):
    """Mission error."""

def _event(db: Session, mission: Mission, event_type: str, message: str) -> None:
    """Event trail."""
    db.add(MissionEvent(mission_id=mission.id,
                        event_type=event_type, message=message))

def _audit(db: Session, actor: User, action: str,
           mission: Mission, details: str = "") -> None:
    """Audit log."""
    db.add(AuditLog(user_id=actor.id, action=action, entity="missions",
                    entity_id=mission.id, details=details))

def _assignment_of(db: Session, mission: Mission):
    """Latest assignment."""
    return (db.query(MissionAssignment)
            .filter(MissionAssignment.mission_id == mission.id)
            .order_by(MissionAssignment.id.desc()).first())

def to_out(db: Session, mission: Mission) -> dict:
    assignment = _assignment_of(db, mission)
    data = {c.name: getattr(mission, c.name) for c in Mission.__table__.columns}
    data["waypoint_count"] = len(mission.waypoints)
    if assignment:
        drone = db.get(Drone, assignment.drone_id)
        operator = db.get(User, assignment.operator_id) if assignment.operator_id else None
        data.update(drone_id=assignment.drone_id,
                    drone_code=drone.code if drone else None,
                    operator_id=assignment.operator_id,
                    operator_name=operator.name if operator else None)
    return data

def list_missions(db, search="", status=None, category=None):
    q = db.query(Mission)
    if status:
        q = q.filter(Mission.status == status)
    if category:
        q = q.filter(Mission.category == category)
    if search:
        like = f"%{search}%"
        q = q.filter(or_(Mission.title.ilike(like), Mission.description.ilike(like)))
    return [to_out(db, m) for m in q.order_by(Mission.id.desc()).all()]

def get_mission(db, mission_id) -> Mission:
    mission = db.get(Mission, mission_id)
    if mission is None:
        raise MissionError("Mission not found")
    return mission

def _check_schedule(mission):
    if mission.scheduled_start and mission.scheduled_end:
        if mission.scheduled_end <= mission.scheduled_start:
            raise MissionError("Scheduled end must be after scheduled start")

def create_mission(db, data: MissionCreate, actor: User) -> Mission:
    mission = Mission(
        title=data.title, category=data.category.value, description=data.description,
        priority=data.priority.value, altitude_m=data.altitude_m, speed_kmh=data.speed_kmh,
        battery_reserve_percent=data.battery_reserve_percent,
        scheduled_start=data.scheduled_start, scheduled_end=data.scheduled_end,
        created_by_id=actor.id,
    )
    _check_schedule(mission)
    db.add(mission)
    db.flush()
    _event(db, mission, "created", f"Mission created by {actor.name}")
    _audit(db, actor, "mission.create", mission, mission.title)
    db.commit()
    db.refresh(mission)
    return mission

def update_mission(db, mission_id, data: MissionUpdate, actor: User) -> Mission:
    mission = get_mission(db, mission_id)
    if mission.status in (MissionStatus.RUNNING, MissionStatus.COMPLETED,
                          MissionStatus.FAILED, MissionStatus.CANCELLED):
        raise MissionError(f"A {mission.status.value} mission cannot be edited")
    changes = data.model_dump(exclude_unset=True)
    for field, value in changes.items():
        setattr(mission, field, value.value if hasattr(value, "value") else value)
    _check_schedule(mission)
    _event(db, mission, "updated", f"Updated fields: {', '.join(changes) or 'none'}")
    _audit(db, actor, "mission.update", mission, str(changes))
    db.commit()
    db.refresh(mission)
    return mission

def duplicate_mission(db, mission_id, actor: User) -> Mission:
    original = get_mission(db, mission_id)
    copy = Mission(
        title=f"{original.title} (copy)", category=original.category,
        description=original.description, priority=original.priority,
        altitude_m=original.altitude_m, speed_kmh=original.speed_kmh,
        battery_reserve_percent=original.battery_reserve_percent,
        created_by_id=actor.id,
    )
    db.add(copy)
    db.flush()
    from app.models.core import Waypoint
    for wp in original.waypoints:
        db.add(Waypoint(mission_id=copy.id, sequence=wp.sequence, name=wp.name,
                        latitude=wp.latitude, longitude=wp.longitude))
    _event(db, copy, "created", f"Duplicated from mission #{original.id}")
    _audit(db, actor, "mission.duplicate", copy, f"from {original.id}")
    db.commit()
    db.refresh(copy)
    return copy

def _check_drone_conflict(db, mission, drone_id):
    """Prevent overlapping."""
    if not (mission.scheduled_start and mission.scheduled_end):
        return
    others = (db.query(Mission)
              .join(MissionAssignment, MissionAssignment.mission_id == Mission.id)
              .filter(MissionAssignment.drone_id == drone_id,
                      Mission.id != mission.id,
                      Mission.status.in_([MissionStatus.ASSIGNED,
                                          MissionStatus.SCHEDULED,
                                          MissionStatus.RUNNING]),
                      Mission.scheduled_start.isnot(None),
                      Mission.scheduled_end.isnot(None),
                      Mission.scheduled_start < mission.scheduled_end,
                      Mission.scheduled_end > mission.scheduled_start)
              .all())
    if others:
        raise MissionError(
            f"Drone is already booked for '{others[0].title}' in that time window")

def assign_drone(db, mission_id, drone_id, operator_id, actor: User) -> Mission:
    mission = get_mission(db, mission_id)
    if mission.status not in (MissionStatus.VALIDATED, MissionStatus.ASSIGNED):
        raise MissionError(
            f"Mission must be validated before assignment (current: {mission.status.value})")
    drone = db.get(Drone, drone_id)
    if drone is None or not drone.is_active:
        raise MissionError("Drone not found or inactive")
    if drone.status != DroneStatus.AVAILABLE:
        raise MissionError(
            f"Drone {drone.code} is {drone.status.value.replace('_', ' ')} "
            "and cannot be assigned — only available drones can take a mission")
    if operator_id is not None:
        operator = db.get(User, operator_id)
        if operator is None or not operator.is_active:
            raise MissionError("Operator not found or inactive")
    _check_drone_conflict(db, mission, drone_id)
    db.add(MissionAssignment(mission_id=mission.id, drone_id=drone_id,
                             operator_id=operator_id))
    mission.status = MissionStatus.ASSIGNED
    _event(db, mission, "assigned",
           f"Drone {drone.code} assigned" + (f", operator #{operator_id}" if operator_id else ""))
    _audit(db, actor, "mission.assign", mission, drone.code)
    db.commit()
    db.refresh(mission)
    return mission

def _latest_assignment(db, mission_id):
    return (db.query(MissionAssignment)
            .filter(MissionAssignment.mission_id == mission_id)
            .order_by(MissionAssignment.id.desc()).first())

def _sync_drone_status(db, mission, to_status):
    """Fleet sync."""
    assignment = _latest_assignment(db, mission.id)
    if assignment is None:
        return
    drone = db.get(Drone, assignment.drone_id)
    if drone is None:
        return
    if to_status == MissionStatus.RUNNING:
        if drone.status in (DroneStatus.MAINTENANCE, DroneStatus.INACTIVE) \
                or not drone.is_active:
            raise MissionError(
                f"Drone {drone.code} is {drone.status.value.replace('_', ' ')} "
                "and cannot start this mission")
        drone.status = DroneStatus.IN_MISSION
    elif to_status in (MissionStatus.COMPLETED, MissionStatus.FAILED):
        if drone.status == DroneStatus.IN_MISSION:
            drone.status = DroneStatus.AVAILABLE

def transition(db, mission_id, to_status: MissionStatus, actor: User) -> Mission:
    mission = get_mission(db, mission_id)
    allowed = MISSION_TRANSITIONS[mission.status]
    if to_status not in allowed:
        raise MissionError(
            f"Invalid transition {mission.status.value} -> {to_status.value}. "
            f"Allowed: {sorted(s.value for s in allowed) or 'none (final state)'}")
    if to_status == MissionStatus.SCHEDULED and not mission.scheduled_start:
        raise MissionError("Set a scheduled start time before scheduling the mission")
    _sync_drone_status(db, mission, to_status)
    old = mission.status
    mission.status = to_status
    _event(db, mission, "transition", f"{old.value} -> {to_status.value} by {actor.name}")
    _audit(db, actor, "mission.transition", mission, f"{old.value}->{to_status.value}")
    db.commit()
    db.refresh(mission)
    return mission

def list_events(db, mission_id):
    get_mission(db, mission_id)
    return (db.query(MissionEvent)
            .filter(MissionEvent.mission_id == mission_id)
            .order_by(MissionEvent.id).all())
