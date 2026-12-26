"""Drone recommendation."""
from datetime import datetime, timedelta

from sqlalchemy.orm import Session

from app.models.core import (
    Drone, DroneStatus, MaintenanceRecord, Mission, MissionAssignment,
    MissionStatus,
)
from app.services.mission_service import get_mission
from app.services.planner_service import haversine_km, list_waypoints

WEIGHTS = {
    "battery_margin": 0.55,
    "battery_health": 0.20,
    "endurance_headroom": 0.25,
}
assert abs(sum(WEIGHTS.values()) - 1.0) < 1e-9, "WEIGHTS must sum to 1.0"

def _clamp(value: float, low: float = 0.0, high: float = 100.0) -> float:
    """Score clamp."""
    return max(low, min(high, value))

def _route(db: Session, mission: Mission, return_to_start: bool):
    waypoints = list_waypoints(db, mission.id)
    points = [(w.latitude, w.longitude) for w in waypoints]
    route = points + ([points[0]] if return_to_start and len(points) > 1 else [])
    total_km = sum(haversine_km(a[0], a[1], b[0], b[1])
                   for a, b in zip(route, route[1:]))
    duration_min = (total_km / mission.speed_kmh * 60) if mission.speed_kmh else 0.0
    return waypoints, total_km, duration_min

def _schedule_conflict(db: Session, mission: Mission, drone_id: int):
    if not (mission.scheduled_start and mission.scheduled_end):
        return None
    other = (db.query(Mission)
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
             .first())
    return other.title if other else None

def _maintenance_state(db: Session, drone_id: int):
    """Maintenance status."""
    record = (db.query(MaintenanceRecord)
              .filter(MaintenanceRecord.drone_id == drone_id,
                      MaintenanceRecord.next_due_at.isnot(None))
              .order_by(MaintenanceRecord.next_due_at.desc()).first())
    if record is None:
        return False, False
    now = datetime.utcnow()
    return record.next_due_at < now, now <= record.next_due_at <= now + timedelta(days=7)

def recommend_drones(db: Session, mission_id: int, return_to_start: bool = True,
                     required_payload_kg: float = 0.0) -> dict:
    mission = get_mission(db, mission_id)
    waypoints, total_km, duration_min = _route(db, mission, return_to_start)
    route_ready = len(waypoints) >= 2
    reserve = mission.battery_reserve_percent

    candidates = []
    for drone in db.query(Drone).order_by(Drone.code).all():
        reasons: list[str] = []
        warnings: list[str] = []
        strengths: list[str] = []

        effective_endurance = drone.max_flight_minutes * (drone.battery_health / 100)
        battery_required = (duration_min / effective_endurance * 100
                            if effective_endurance > 0 else 100.0)
        remaining = drone.battery_percent - battery_required
        margin_above_reserve = remaining - reserve

        if not route_ready:
            reasons.append("Route incomplete: add at least 2 waypoints before "
                           "a drone can be recommended.")
        if not drone.is_active:
            reasons.append(f"{drone.code} is deactivated (inactive) and cannot be assigned.")
        elif drone.status != DroneStatus.AVAILABLE:
            reasons.append(
                f"{drone.code} is {drone.status.value.replace('_', ' ')} — "
                "only available drones can take a mission.")
        if effective_endurance <= 0:
            reasons.append(f"{drone.code} has no usable endurance "
                           f"(battery health {drone.battery_health:.0f}%).")
        else:
            if route_ready and duration_min > effective_endurance:
                reasons.append(
                    f"Flight time {duration_min:.1f} min exceeds {drone.code}'s "
                    f"effective endurance {effective_endurance:.1f} min "
                    f"({drone.max_flight_minutes:.0f} min rated x "
                    f"{drone.battery_health:.0f}% health).")
            if route_ready and battery_required > drone.battery_percent - reserve:
                reasons.append(
                    f"Battery insufficient: mission needs {battery_required:.1f}%, "
                    f"{drone.code} has {drone.battery_percent:.0f}% with a "
                    f"{reserve:.0f}% reserve (usable "
                    f"{drone.battery_percent - reserve:.1f}%).")
        if required_payload_kg > 0 and drone.payload_capacity_kg < required_payload_kg:
            reasons.append(
                f"Payload too small: mission needs {required_payload_kg:.1f} kg, "
                f"{drone.code} carries {drone.payload_capacity_kg:.1f} kg.")
        conflict = _schedule_conflict(db, mission, drone.id)
        if conflict:
            reasons.append(f"{drone.code} is already booked for '{conflict}' "
                           "in this mission's time window.")
        overdue, due_soon = _maintenance_state(db, drone.id)
        if overdue:
            reasons.append(f"{drone.code}'s maintenance is overdue — service it "
                           "before assigning a mission.")
        elif due_soon:
            warnings.append(f"{drone.code}'s maintenance is due within 7 days.")
        if drone.battery_health < 70:
            warnings.append(f"Battery health is low ({drone.battery_health:.0f}%).")

        eligible = not reasons
        score = None
        components = None
        if eligible:
            margin_score = _clamp(margin_above_reserve / max(100 - reserve, 1) * 100)
            headroom_score = _clamp(
                (effective_endurance - duration_min) / effective_endurance * 100
                if effective_endurance > 0 else 0)
            components = {
                "battery_margin": round(margin_score, 1),
                "battery_health": round(_clamp(drone.battery_health), 1),
                "endurance_headroom": round(headroom_score, 1),
            }
            score = round(sum(components[k] * WEIGHTS[k] for k in WEIGHTS), 1)
            strengths.append(
                f"Returns with {remaining:.1f}% battery "
                f"({margin_above_reserve:.1f}% above the {reserve:.0f}% reserve).")
            strengths.append(
                f"Endurance headroom {effective_endurance - duration_min:.1f} min "
                f"of {effective_endurance:.1f} min effective.")
            if required_payload_kg > 0:
                strengths.append(
                    f"Payload {drone.payload_capacity_kg:.1f} kg covers the "
                    f"{required_payload_kg:.1f} kg requirement.")

        candidates.append({
            "drone_id": drone.id,
            "drone_code": drone.code,
            "drone_name": drone.name,
            "model": drone.model,
            "status": drone.status.value,
            "is_active": drone.is_active,
            "eligible": eligible,
            "score": score,
            "score_components": components,
            "battery_percent": drone.battery_percent,
            "battery_health": drone.battery_health,
            "battery_required_percent": round(battery_required, 2),
            "remaining_battery_percent": round(remaining, 2),
            "margin_above_reserve_percent": round(margin_above_reserve, 2),
            "effective_endurance_minutes": round(effective_endurance, 2),
            "payload_capacity_kg": drone.payload_capacity_kg,
            "reasons": reasons,
            "warnings": warnings,
            "strengths": strengths,
        })

    candidates.sort(key=lambda c: (not c["eligible"], -(c["score"] or 0), c["drone_code"]))
    for i, c in enumerate(candidates, start=1):
        c["rank"] = i if c["eligible"] else None

    best = next((c for c in candidates if c["eligible"]), None)
    if not route_ready:
        summary = ("Add at least 2 waypoints in the Mission Planner — "
                   "no drone can be recommended for an incomplete route.")
    elif best:
        summary = (f"Best drone: {best['drone_code']} ({best['drone_name']}), "
                   f"score {best['score']}/100 — returns with "
                   f"{best['remaining_battery_percent']:.1f}% battery, "
                   f"{best['margin_above_reserve_percent']:.1f}% above reserve. "
                   f"{sum(1 for c in candidates if c['eligible'])} of "
                   f"{len(candidates)} drones are eligible.")
    else:
        summary = ("No eligible drone for this mission — every drone was "
                   "rejected; see the reason under each one.")

    return {
        "mission_id": mission.id,
        "mission_title": mission.title,
        "waypoint_count": len(waypoints),
        "route_ready": route_ready,
        "distance_km": round(total_km, 3),
        "duration_minutes": round(duration_min, 2),
        "return_to_start": return_to_start,
        "required_payload_kg": required_payload_kg,
        "battery_reserve_percent": reserve,
        "weights": WEIGHTS,
        "best_drone_id": best["drone_id"] if best else None,
        "best_drone_code": best["drone_code"] if best else None,
        "summary": summary,
        "candidates": candidates,
    }
