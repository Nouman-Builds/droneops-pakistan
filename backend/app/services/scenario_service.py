"""Scenario analysis."""
import json

from sqlalchemy.orm import Session

from app.models.core import (
    AuditLog, Drone, DroneStatus, Scenario, ScenarioAssignment,
    ScenarioLocation, ScenarioParameter, ScenarioResult, User,
)
from app.services.planner_service import haversine_km
from app.services.recommendation_service import WEIGHTS, _clamp, _maintenance_state

PRIORITY_ORDER = {"critical": 0, "high": 1, "normal": 2, "low": 3}
DEFAULT_PARAMETERS = {
    "battery_reserve_percent": 20.0, "required_payload_kg": 0.0,
    "speed_kmh": 45.0, "altitude_m": 120.0, "base_name": "",
    "base_latitude": None, "base_longitude": None, "notes": "",
}

class ScenarioError(Exception):
    pass

def _audit(db, actor, action, scenario_id, details=""):
    db.add(AuditLog(user_id=actor.id if actor else None, action=action,
                    entity="scenarios", entity_id=scenario_id, details=details))

def get_scenario(db: Session, scenario_id: int) -> Scenario:
    scenario = db.get(Scenario, scenario_id)
    if scenario is None:
        raise ScenarioError("Scenario not found")
    return scenario

def scenario_out(db: Session, scenario: Scenario) -> dict:
    return {
        "id": scenario.id, "title": scenario.title,
        "description": scenario.description, "category": scenario.category,
        "created_by_id": scenario.created_by_id,
        "created_at": scenario.created_at,
        "location_count": db.query(ScenarioLocation)
        .filter(ScenarioLocation.scenario_id == scenario.id).count(),
        "result_count": db.query(ScenarioResult)
        .filter(ScenarioResult.scenario_id == scenario.id).count(),
    }

def list_scenarios(db: Session, search: str = ""):
    query = db.query(Scenario)
    if search:
        like = f"%{search}%"
        query = query.filter(Scenario.title.ilike(like) | Scenario.category.ilike(like))
    return [scenario_out(db, s) for s in query.order_by(Scenario.id.desc()).all()]

def create_scenario(db, data, actor: User):
    scenario = Scenario(title=data.title.strip(), description=data.description,
                        category=data.category, created_by_id=actor.id)
    db.add(scenario)
    db.flush()
    _audit(db, actor, "scenario.create", scenario.id, scenario.title)
    db.commit()
    db.refresh(scenario)
    return scenario_out(db, scenario)

def update_scenario(db, scenario_id, data: dict, actor: User):
    scenario = get_scenario(db, scenario_id)
    for field, value in data.items():
        if value is not None:
            setattr(scenario, field, value.strip() if isinstance(value, str) else value)
    _audit(db, actor, "scenario.update", scenario.id, scenario.title)
    db.commit()
    db.refresh(scenario)
    return scenario_out(db, scenario)

def delete_scenario(db, scenario_id, actor: User):
    scenario = get_scenario(db, scenario_id)
    title = scenario.title
    db.delete(scenario)
    _audit(db, actor, "scenario.delete", scenario_id, title)
    db.commit()
    return {"deleted": True, "id": scenario_id, "title": title}

def list_locations(db, scenario_id):
    get_scenario(db, scenario_id)
    locations = (db.query(ScenarioLocation)
                 .filter(ScenarioLocation.scenario_id == scenario_id).all())
    return sorted(locations,
                  key=lambda l: (PRIORITY_ORDER.get(l.priority, 2), l.id))

def add_location(db, scenario_id, data, actor: User):
    get_scenario(db, scenario_id)
    location = ScenarioLocation(scenario_id=scenario_id, name=data.name.strip(),
                                latitude=data.latitude, longitude=data.longitude,
                                priority=data.priority,
                                estimated_duration_minutes=data.estimated_duration_minutes)
    db.add(location)
    db.flush()
    _audit(db, actor, "scenario.location.add", scenario_id,
           f"{location.name} ({location.latitude}, {location.longitude})")
    db.commit()
    db.refresh(location)
    return location

def _get_location(db, scenario_id, location_id):
    get_scenario(db, scenario_id)
    location = db.get(ScenarioLocation, location_id)
    if location is None or location.scenario_id != scenario_id:
        raise ScenarioError("Scenario location not found")
    return location

def update_location(db, scenario_id, location_id, data: dict, actor: User):
    location = _get_location(db, scenario_id, location_id)
    for field, value in data.items():
        if value is not None:
            setattr(location, field, value.strip() if isinstance(value, str) else value)
    _audit(db, actor, "scenario.location.update", scenario_id, location.name)
    db.commit()
    db.refresh(location)
    return location

def delete_location(db, scenario_id, location_id, actor: User):
    location = _get_location(db, scenario_id, location_id)
    name = location.name
    (db.query(ScenarioAssignment)
     .filter(ScenarioAssignment.location_id == location_id)
     .update({"location_id": None}))
    db.delete(location)
    _audit(db, actor, "scenario.location.delete", scenario_id, name)
    db.commit()
    return {"deleted": True, "id": location_id, "name": name}

def get_parameters(db, scenario_id) -> dict:
    get_scenario(db, scenario_id)
    row = (db.query(ScenarioParameter)
           .filter(ScenarioParameter.scenario_id == scenario_id)
           .order_by(ScenarioParameter.id.desc()).first())
    params = dict(DEFAULT_PARAMETERS)
    if row is None:
        return params
    params["battery_reserve_percent"] = row.battery_reserve_percent
    try:
        stored = json.loads(row.constraints or "{}")
        if isinstance(stored, dict):
            params.update({k: v for k, v in stored.items() if k in DEFAULT_PARAMETERS})
    except (ValueError, TypeError):
        params["notes"] = row.constraints or ""
    return params

def set_parameters(db, scenario_id, data, actor: User) -> dict:
    get_scenario(db, scenario_id)
    if (data.base_latitude is None) != (data.base_longitude is None):
        raise ScenarioError("Base latitude and longitude must be given together")
    row = (db.query(ScenarioParameter)
           .filter(ScenarioParameter.scenario_id == scenario_id)
           .order_by(ScenarioParameter.id.desc()).first())
    if row is None:
        row = ScenarioParameter(scenario_id=scenario_id)
        db.add(row)
    row.battery_reserve_percent = data.battery_reserve_percent
    row.constraints = json.dumps({
        "required_payload_kg": data.required_payload_kg,
        "speed_kmh": data.speed_kmh, "altitude_m": data.altitude_m,
        "base_name": data.base_name, "base_latitude": data.base_latitude,
        "base_longitude": data.base_longitude, "notes": data.notes,
    })
    _audit(db, actor, "scenario.parameters.update", scenario_id,
           f"reserve {data.battery_reserve_percent:.0f}%")
    db.commit()
    return get_parameters(db, scenario_id)

def _evaluate(db, drone, distance_km, duration_min, params):
    reserve = params["battery_reserve_percent"]
    payload = params["required_payload_kg"]
    reasons, warnings = [], []
    effective = drone.max_flight_minutes * (drone.battery_health / 100)
    battery_required = duration_min / effective * 100 if effective > 0 else 100.0
    remaining = drone.battery_percent - battery_required
    margin = remaining - reserve
    if not drone.is_active:
        reasons.append(f"{drone.code} is deactivated (inactive) and cannot be assigned.")
    elif drone.status != DroneStatus.AVAILABLE:
        reasons.append(f"{drone.code} is {drone.status.value.replace('_', ' ')} — "
                       "only available drones can take a location.")
    if effective <= 0:
        reasons.append(f"{drone.code} has no usable endurance "
                       f"(battery health {drone.battery_health:.0f}%).")
    else:
        if duration_min > effective:
            reasons.append(f"Flight time {duration_min:.1f} min exceeds {drone.code}'s "
                           f"effective endurance {effective:.1f} min.")
        if battery_required > drone.battery_percent - reserve:
            reasons.append(f"Battery insufficient: location needs {battery_required:.1f}%, "
                           f"{drone.code} has {drone.battery_percent:.0f}% with a "
                           f"{reserve:.0f}% reserve.")
    if payload > 0 and drone.payload_capacity_kg < payload:
        reasons.append(f"Payload too small: needs {payload:.1f} kg, "
                       f"{drone.code} carries {drone.payload_capacity_kg:.1f} kg.")
    overdue, due_soon = _maintenance_state(db, drone.id)
    if overdue:
        reasons.append(f"{drone.code}'s maintenance is overdue.")
    elif due_soon:
        warnings.append(f"{drone.code}'s maintenance is due within 7 days.")
    eligible = not reasons
    score = None
    if eligible:
        components = {
            "battery_margin": _clamp(margin / max(100 - reserve, 1) * 100),
            "battery_health": _clamp(drone.battery_health),
            "endurance_headroom": _clamp((effective - duration_min) / effective * 100),
        }
        score = round(sum(components[k] * WEIGHTS[k] for k in WEIGHTS), 1)
    return {
        "drone_id": drone.id, "drone_code": drone.code, "drone_name": drone.name,
        "status": drone.status.value, "is_active": drone.is_active,
        "eligible": eligible, "score": score,
        "battery_percent": drone.battery_percent,
        "battery_required_percent": round(battery_required, 2),
        "remaining_battery_percent": round(remaining, 2),
        "reasons": reasons, "warnings": warnings,
    }

def analyze_scenario(db, scenario_id, actor: User) -> dict:
    scenario = get_scenario(db, scenario_id)
    locations = list_locations(db, scenario_id)
    if not locations:
        raise ScenarioError("Add at least one location before analyzing this scenario")
    params = get_parameters(db, scenario_id)
    if params["base_latitude"] is not None:
        base = (params["base_latitude"], params["base_longitude"])
        base_name = params["base_name"] or "Scenario base"
    else:
        base = (locations[0].latitude, locations[0].longitude)
        base_name = params["base_name"] or f"{locations[0].name} (first location as base)"
    drones = db.query(Drone).order_by(Drone.code).all()
    used: set[int] = set()
    per_location = []
    for location in locations:
        one_way = haversine_km(base[0], base[1], location.latitude, location.longitude)
        distance_km = round(one_way * 2, 3)
        travel_min = distance_km / params["speed_kmh"] * 60
        duration_min = round(travel_min + location.estimated_duration_minutes, 2)
        candidates = []
        for drone in drones:
            cand = _evaluate(db, drone, distance_km, duration_min, params)
            if drone.id in used:
                cand["eligible"] = False
                cand["score"] = None
                cand["reasons"] = [f"{drone.code} is already assigned to another "
                                    "location in this run (no double assignment)."] \
                    + cand["reasons"]
            candidates.append(cand)
        candidates.sort(key=lambda c: (not c["eligible"], -(c["score"] or 0),
                                       c["drone_code"]))
        best = next((c for c in candidates if c["eligible"]), None)
        if best:
            used.add(best["drone_id"])
            explanation = (f"{best['drone_code']} ({best['drone_name']}) assigned, "
                           f"score {best['score']}/100, returns with "
                           f"{best['remaining_battery_percent']:.1f}% battery.")
        else:
            explanation = ("No eligible drone: " + "; ".join(
                f"{c['drone_code']}: {c['reasons'][0]}" for c in candidates)
                if candidates else "No eligible drone: fleet is empty.")
        per_location.append({
            "location_id": location.id, "location_name": location.name,
            "priority": location.priority, "latitude": location.latitude,
            "longitude": location.longitude, "distance_km": distance_km,
            "duration_minutes": duration_min,
            "assigned_drone_id": best["drone_id"] if best else None,
            "assigned_drone_code": best["drone_code"] if best else None,
            "assigned_drone_name": best["drone_name"] if best else None,
            "score": best["score"] if best else None,
            "feasible": best is not None,
            "battery_required_percent": best["battery_required_percent"] if best else 0,
            "remaining_battery_percent": best["remaining_battery_percent"] if best else None,
            "explanation": explanation, "candidates": candidates,
        })
    covered = sum(1 for item in per_location if item["feasible"])
    uncovered = len(per_location) - covered
    summary = (f"{covered} of {len(per_location)} location(s) covered from "
               f"{base_name}; {uncovered} uncovered. Simulation only — "
               "no drone status was changed.")
    result = ScenarioResult(scenario_id=scenario.id, summary=summary,
                            covered_locations=covered, uncovered_locations=uncovered)
    db.add(result)
    db.flush()
    for item in per_location:
        db.add(ScenarioAssignment(
            result_id=result.id, location_id=item["location_id"],
            drone_id=item["assigned_drone_id"], feasible=item["feasible"],
            explanation=item["explanation"],
            estimated_battery_use_percent=item["battery_required_percent"]))
    _audit(db, actor, "scenario.analyze", scenario.id, summary)
    db.commit()
    db.refresh(result)
    return {
        "result_id": result.id, "scenario_id": scenario.id,
        "scenario_title": scenario.title, "created_at": result.created_at,
        "summary": summary, "covered_locations": covered,
        "uncovered_locations": uncovered, "base_name": base_name,
        "base_latitude": base[0], "base_longitude": base[1],
        "parameters": params, "weights": WEIGHTS, "locations": per_location,
    }

def list_results(db, scenario_id):
    get_scenario(db, scenario_id)
    results = (db.query(ScenarioResult)
               .filter(ScenarioResult.scenario_id == scenario_id)
               .order_by(ScenarioResult.id.desc()).all())
    out = []
    for result in results:
        assignments = []
        for a in result.assignments:
            location = db.get(ScenarioLocation, a.location_id) if a.location_id else None
            drone = db.get(Drone, a.drone_id) if a.drone_id else None
            assignments.append({
                "id": a.id, "location_id": a.location_id,
                "location_name": location.name if location else "(deleted location)",
                "drone_id": a.drone_id,
                "drone_code": drone.code if drone else None,
                "drone_name": drone.name if drone else None,
                "feasible": a.feasible, "explanation": a.explanation,
                "estimated_battery_use_percent": a.estimated_battery_use_percent,
            })
        out.append({
            "result_id": result.id, "scenario_id": scenario_id,
            "created_at": result.created_at, "summary": result.summary,
            "covered_locations": result.covered_locations,
            "uncovered_locations": result.uncovered_locations,
            "assignments": assignments,
        })
    return out
