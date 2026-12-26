"""Flight simulator."""
import json

from sqlalchemy.orm import Session

from app.models.core import (
    AuditLog, Drone, DroneStatus, Execution, MissionAssignment,
    MissionEvent, MissionStatus, User, utcnow,
)
from app.services import mission_service, planner_service
from app.services.mission_service import MissionError, get_mission

ACTIVE_RESULTS = ("running", "paused")

def _event(db, mission, event_type, message):
    db.add(MissionEvent(mission_id=mission.id, event_type=event_type, message=message))

def _audit(db, actor, action, mission, details=""):
    db.add(AuditLog(user_id=actor.id, action=action, entity="missions",
                    entity_id=mission.id, details=details))

def _state(execution: Execution) -> dict:
    try:
        return json.loads(execution.notes or "{}")
    except (ValueError, TypeError):
        return {}

def _save_state(execution: Execution, state: dict):
    execution.notes = json.dumps(state)

def to_out(db: Session, execution: Execution) -> dict:
    mission = get_mission(db, execution.mission_id)
    drone = db.get(Drone, execution.drone_id) if execution.drone_id else None
    state = _state(execution)
    return {
        "execution_id": execution.id,
        "mission_id": execution.mission_id,
        "mission_title": mission.title,
        "mission_status": mission.status.value,
        "drone_id": execution.drone_id,
        "drone_code": drone.code if drone else None,
        "drone_status": drone.status.value if drone else None,
        "result": execution.result,
        "progress_percent": state.get("progress_percent", 0),
        "current_waypoint_index": state.get("current_waypoint_index", 0),
        "waypoint_count": state.get("waypoint_count", len(mission.waypoints)),
        "battery_start_percent": state.get("battery_start_percent"),
        "battery_remaining_percent": state.get("battery_remaining_percent"),
        "battery_used_percent": execution.battery_used_percent,
        "distance_km": execution.distance_km,
        "duration_minutes": state.get("duration_minutes"),
        "return_to_start": state.get("return_to_start", True),
        "started_at": execution.started_at,
        "finished_at": execution.finished_at,
        "explanation": state.get("explanation", ""),
    }

def _latest_execution(db, mission_id):
    return (db.query(Execution)
            .filter(Execution.mission_id == mission_id)
            .order_by(Execution.id.desc()).first())

def _active_execution(db, mission_id) -> Execution:
    execution = _latest_execution(db, mission_id)
    if execution is None or execution.result not in ACTIVE_RESULTS:
        raise MissionError("No active simulation for this mission — start one first")
    return execution

def get_simulation(db, mission_id):
    get_mission(db, mission_id)
    execution = _latest_execution(db, mission_id)
    return to_out(db, execution) if execution else None

def start_simulation(db, mission_id, return_to_start, actor: User) -> dict:
    mission = get_mission(db, mission_id)
    if mission.status != MissionStatus.SCHEDULED:
        raise MissionError(
            f"Simulation can only start from a scheduled mission "
            f"(current: {mission.status.value}). Validate, assign a drone, "
            "set scheduled times, then press Schedule first.")
    assignment = (db.query(MissionAssignment)
                  .filter(MissionAssignment.mission_id == mission_id)
                  .order_by(MissionAssignment.id.desc()).first())
    if assignment is None:
        raise MissionError("No drone assigned to this mission — assign one before simulating")
    drone = db.get(Drone, assignment.drone_id)
    if drone is None or not drone.is_active:
        raise MissionError("Assigned drone not found or inactive")
    if drone.status != DroneStatus.AVAILABLE:
        raise MissionError(
            f"Drone {drone.code} is {drone.status.value.replace('_', ' ')} "
            "and cannot start this simulation — only an available drone can fly")
    waypoints = planner_service.list_waypoints(db, mission_id)
    if len(waypoints) < 2:
        raise MissionError(
            "Add at least 2 waypoints in the Mission Planner before simulating "
            f"(current: {len(waypoints)})")
    existing = _latest_execution(db, mission_id)
    if existing and existing.result in ACTIVE_RESULTS:
        raise MissionError("A simulation is already running for this mission")
    plan = planner_service.calculate_plan(db, mission_id, drone_id=drone.id,
                                          return_to_start=return_to_start)
    if not plan["feasible"]:
        raise MissionError(
            "NO-GO — simulation blocked: " + " ".join(plan["reasons"]))

    mission_service.transition(db, mission_id, MissionStatus.RUNNING, actor)
    execution = Execution(
        mission_id=mission_id, drone_id=drone.id, result="running",
        distance_km=plan["distance_km"], battery_used_percent=0,
    )
    _save_state(execution, {
        "progress_percent": 0,
        "current_waypoint_index": 0,
        "waypoint_count": len(waypoints),
        "battery_start_percent": drone.battery_percent,
        "battery_remaining_percent": drone.battery_percent,
        "battery_required_percent": plan["battery_required_percent"],
        "planned_remaining_percent": plan["remaining_battery_percent"],
        "duration_minutes": plan["duration_minutes"],
        "return_to_start": return_to_start,
        "explanation": plan["explanation"],
    })
    db.add(execution)
    _event(db, mission, "simulation_started",
           f"Simulation started by {actor.name} with {drone.code}: "
           f"{plan['distance_km']} km, {plan['duration_minutes']} min, "
           f"battery needed {plan['battery_required_percent']}%")
    _audit(db, actor, "simulation.start", mission, drone.code)
    db.commit()
    db.refresh(execution)
    return to_out(db, execution)

def report_progress(db, mission_id, progress_percent, current_waypoint_index,
                    battery_remaining_percent, actor: User) -> dict:
    mission = get_mission(db, mission_id)
    execution = _active_execution(db, mission_id)
    if execution.result == "paused":
        raise MissionError("Simulation is paused — resume it before reporting progress")
    state = _state(execution)
    if progress_percent < state.get("progress_percent", 0):
        raise MissionError("Progress cannot go backwards")
    if current_waypoint_index > state.get("waypoint_count", 0):
        raise MissionError("Waypoint index is beyond this mission's route")
    state.update(progress_percent=round(progress_percent, 2),
                 current_waypoint_index=current_waypoint_index,
                 battery_remaining_percent=round(battery_remaining_percent, 2))
    _save_state(execution, state)
    execution.battery_used_percent = round(
        max(0.0, state.get("battery_start_percent", 0) - battery_remaining_percent), 2)
    db.commit()
    db.refresh(execution)
    return to_out(db, execution)

def pause_simulation(db, mission_id, actor: User) -> dict:
    mission = get_mission(db, mission_id)
    execution = _active_execution(db, mission_id)
    if execution.result != "running":
        raise MissionError("Only a running simulation can be paused")
    execution.result = "paused"
    _event(db, mission, "simulation_paused", f"Simulation paused by {actor.name}")
    _audit(db, actor, "simulation.pause", mission)
    db.commit()
    db.refresh(execution)
    return to_out(db, execution)

def resume_simulation(db, mission_id, actor: User) -> dict:
    mission = get_mission(db, mission_id)
    execution = _active_execution(db, mission_id)
    if execution.result != "paused":
        raise MissionError("Only a paused simulation can be resumed")
    execution.result = "running"
    _event(db, mission, "simulation_resumed", f"Simulation resumed by {actor.name}")
    _audit(db, actor, "simulation.resume", mission)
    db.commit()
    db.refresh(execution)
    return to_out(db, execution)

def _finish(db, mission_id, actor, result, battery_remaining_percent, reason=""):
    mission = get_mission(db, mission_id)
    execution = _active_execution(db, mission_id)
    state = _state(execution)
    if battery_remaining_percent is None:
        battery_remaining_percent = (
            state.get("planned_remaining_percent")
            if result == "completed"
            else state.get("battery_remaining_percent",
                           state.get("battery_start_percent", 0)))
    remaining = max(0.0, min(100.0, float(battery_remaining_percent)))
    state.update(
        progress_percent=100 if result == "completed" else state.get("progress_percent", 0),
        battery_remaining_percent=round(remaining, 2),
    )
    _save_state(execution, state)
    execution.result = result
    execution.finished_at = utcnow()
    execution.battery_used_percent = round(
        max(0.0, state.get("battery_start_percent", remaining) - remaining), 2)
    db.flush()

    drone = db.get(Drone, execution.drone_id) if execution.drone_id else None
    if drone is not None:
        drone.battery_percent = round(remaining)
    to_status = (MissionStatus.COMPLETED if result == "completed"
                 else MissionStatus.FAILED)
    mission_service.transition(db, mission_id, to_status, actor)

    if result == "completed":
        _event(db, mission, "simulation_completed",
               f"Simulated route finished; mission completed by {actor.name}. "
               f"Drone returned with {remaining:.1f}% battery.")
        _audit(db, actor, "simulation.complete", mission,
               f"battery remaining {remaining:.1f}%")
    else:
        _event(db, mission, "simulation_aborted",
               f"Simulation aborted by {actor.name}"
               + (f": {reason}" if reason else "")
               + f". Mission marked failed; drone returned with {remaining:.1f}% battery.")
        _audit(db, actor, "simulation.abort", mission, reason)
    db.commit()
    db.refresh(execution)
    return to_out(db, execution)

def complete_simulation(db, mission_id, battery_remaining_percent, actor: User) -> dict:
    return _finish(db, mission_id, actor, "completed", battery_remaining_percent)

def abort_simulation(db, mission_id, battery_remaining_percent, reason, actor: User) -> dict:
    return _finish(db, mission_id, actor, "aborted", battery_remaining_percent, reason)
