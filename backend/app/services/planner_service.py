"""Route planning."""
import math

from sqlalchemy.orm import Session

from app.models.core import AuditLog, Drone, Mission, MissionAssignment, User, Waypoint
from app.services.mission_service import MissionError, get_mission

EARTH_RADIUS_KM = 6371.0

def haversine_km(lat1: float, lon1: float,
                 lat2: float, lon2: float) -> float:
    """Great-circle distance."""
    phi1, phi2 = math.radians(lat1), math.radians(lat2)
    delta_phi = math.radians(lat2 - lat1)
    delta_lambda = math.radians(lon2 - lon1)
    a = (math.sin(delta_phi / 2) ** 2
         + math.cos(phi1) * math.cos(phi2)
         * math.sin(delta_lambda / 2) ** 2)
    return 2 * EARTH_RADIUS_KM * math.asin(math.sqrt(a))

def list_waypoints(db: Session, mission_id: int):
    get_mission(db, mission_id)
    return (db.query(Waypoint).filter(Waypoint.mission_id == mission_id)
            .order_by(Waypoint.sequence).all())

def add_waypoint(db, mission_id, name, latitude, longitude, actor: User):
    mission = get_mission(db, mission_id)
    count = db.query(Waypoint).filter(Waypoint.mission_id == mission_id).count()
    wp = Waypoint(mission_id=mission_id, sequence=count + 1,
                  name=name or f"Waypoint {count + 1}",
                  latitude=latitude, longitude=longitude)
    db.add(wp)
    db.add(AuditLog(user_id=actor.id, action="waypoint.add", entity="missions",
                    entity_id=mission.id, details=f"{wp.name} ({latitude}, {longitude})"))
    db.commit()
    db.refresh(wp)
    return wp

def update_waypoint(db, mission_id, waypoint_id, data: dict, actor: User):
    get_mission(db, mission_id)
    wp = db.get(Waypoint, waypoint_id)
    if wp is None or wp.mission_id != mission_id:
        raise MissionError("Waypoint not found")
    for field, value in data.items():
        if value is not None:
            setattr(wp, field, value)
    db.commit()
    db.refresh(wp)
    return wp

def delete_waypoint(db, mission_id, waypoint_id, actor: User):
    get_mission(db, mission_id)
    wp = db.get(Waypoint, waypoint_id)
    if wp is None or wp.mission_id != mission_id:
        raise MissionError("Waypoint not found")
    db.delete(wp)
    db.flush()
    remaining = list_waypoints(db, mission_id)
    for i, item in enumerate(remaining, start=1):
        item.sequence = i
    db.commit()

def reorder_waypoints(db, mission_id, ordered_ids: list[int], actor: User):
    get_mission(db, mission_id)
    waypoints = list_waypoints(db, mission_id)
    if sorted(ordered_ids) != sorted(w.id for w in waypoints):
        raise MissionError("Reorder list must contain exactly this mission's waypoint IDs")
    by_id = {w.id: w for w in waypoints}
    for i, wp_id in enumerate(ordered_ids, start=1):
        by_id[wp_id].sequence = i
    db.commit()
    return list_waypoints(db, mission_id)

def calculate_plan(db, mission_id, drone_id=None, return_to_start=True) -> dict:
    mission = get_mission(db, mission_id)
    waypoints = list_waypoints(db, mission_id)
    reasons: list[str] = []
    warnings: list[str] = []
    legs = []
    total_km = 0.0
    points = [(w.latitude, w.longitude, w.name) for w in waypoints]
    route = points + ([points[0]] if return_to_start and len(points) > 1 else [])
    for (lat1, lon1, n1), (lat2, lon2, n2) in zip(route, route[1:]):
        km = haversine_km(lat1, lon1, lat2, lon2)
        total_km += km
        legs.append({"from": n1, "to": n2, "distance_km": round(km, 3)})
    duration_min = (total_km / mission.speed_kmh * 60) if mission.speed_kmh else 0

    if len(waypoints) < 2:
        reasons.append("Add at least 2 waypoints (start + destination) to plan a route.")

    drone = None
    if drone_id:
        drone = db.get(Drone, drone_id)
        if drone is None:
            raise MissionError("Drone not found")
    else:
        assignment = (db.query(MissionAssignment)
                      .filter(MissionAssignment.mission_id == mission_id)
                      .order_by(MissionAssignment.id.desc()).first())
        if assignment:
            drone = db.get(Drone, assignment.drone_id)

    battery_required = None
    remaining = None
    effective_endurance = None
    if drone is None:
        reasons.append("No drone selected or assigned — battery feasibility cannot be checked.")
    else:
        if drone.status.value != "available":
            warnings.append(
                f"{drone.code} is currently {drone.status.value.replace('_', ' ')} — "
                "this is a what-if calculation only; it cannot be assigned until it is available.")
        effective_endurance = drone.max_flight_minutes * (drone.battery_health / 100)
        if effective_endurance <= 0:
            reasons.append(f"Drone {drone.code} has no usable endurance (battery health {drone.battery_health}%).")
            battery_required = 100.0
        else:
            battery_required = duration_min / effective_endurance * 100
        remaining = drone.battery_percent - battery_required
        usable = drone.battery_percent - mission.battery_reserve_percent
        if battery_required > usable:
            reasons.append(
                f"Battery insufficient: mission needs {battery_required:.1f}%, "
                f"{drone.code} has {drone.battery_percent:.0f}% with a "
                f"{mission.battery_reserve_percent:.0f}% reserve "
                f"(usable {usable:.1f}%). Shorten the route, lower the reserve, "
                "or pick a drone with more battery/endurance.")
        if duration_min > effective_endurance:
            reasons.append(
                f"Flight time {duration_min:.1f} min exceeds {drone.code}'s effective "
                f"endurance {effective_endurance:.1f} min "
                f"({drone.max_flight_minutes:.0f} min rated x {drone.battery_health:.0f}% health).")

    feasible = not reasons
    explanation = (
        f"Route {total_km:.2f} km, about {duration_min:.1f} min at {mission.speed_kmh:.0f} km/h. "
        + (f"{drone.code}: battery {drone.battery_percent:.0f}%, mission needs "
           f"{battery_required:.1f}%, reserve {mission.battery_reserve_percent:.0f}%, "
           f"remaining after mission {remaining:.1f}%. "
           + ("Mission is feasible under the configured simulation assumptions."
              if feasible else "Mission is NOT feasible yet.")
           if drone else "Select a drone to check battery feasibility.")
    )
    return {
        "mission_id": mission_id,
        "waypoint_count": len(waypoints),
        "distance_km": round(total_km, 3),
        "duration_minutes": round(duration_min, 2),
        "return_to_start": return_to_start,
        "legs": legs,
        "drone_id": drone.id if drone else None,
        "drone_code": drone.code if drone else None,
        "battery_percent": drone.battery_percent if drone else None,
        "battery_required_percent": round(battery_required, 2) if battery_required is not None else None,
        "battery_reserve_percent": mission.battery_reserve_percent,
        "remaining_battery_percent": round(remaining, 2) if remaining is not None else None,
        "effective_endurance_minutes": round(effective_endurance, 2) if effective_endurance else None,
        "feasible": feasible,
        "reasons": reasons,
        "warnings": warnings,
        "explanation": explanation,
    }
