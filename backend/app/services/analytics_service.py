"""Analytics engine."""
from __future__ import annotations

import io
from collections import Counter
from datetime import datetime, timedelta

from sqlalchemy.orm import Session

from app.models.core import (
    Drone, DroneStatus, Execution, MaintenanceRecord, Mission,
    MissionAssignment, MissionStatus, Scenario, ScenarioResult,
)

LOW_BATTERY_THRESHOLD = 25.0

def _pct(part: float, whole: float) -> float:
    return round(part / whole * 100, 2) if whole else 0.0

def _drone_counts(drones: list[Drone]) -> dict:
    active = [d for d in drones if d.is_active]
    return {
        "total_drones": len(drones),
        "active_drones": len(active),
        "available": sum(1 for d in active if d.status == DroneStatus.AVAILABLE),
        "in_mission": sum(1 for d in active if d.status == DroneStatus.IN_MISSION),
        "maintenance": sum(1 for d in active if d.status == DroneStatus.MAINTENANCE),
        "inactive": sum(1 for d in drones
                        if not d.is_active or d.status == DroneStatus.INACTIVE),
    }

def _mission_counts(missions: list[Mission]) -> dict:
    by_status = Counter(m.status.value for m in missions)
    counts = {s.value: by_status.get(s.value, 0) for s in MissionStatus}
    completed, failed = counts["completed"], counts["failed"]
    return {
        "total_missions": len(missions),
        "missions_by_status": counts,
        "completed": completed,
        "failed": failed,
        "completion_percent": _pct(completed, completed + failed),
        "failure_percent": _pct(failed, completed + failed),
        "completion_of_total_percent": _pct(completed, len(missions)),
    }

def _alerts(db: Session, drones: list[Drone]) -> dict:
    now = datetime.utcnow()
    low_battery = [
        {"drone_id": d.id, "code": d.code, "name": d.name,
         "battery_percent": d.battery_percent, "status": d.status.value}
        for d in drones if d.is_active and d.battery_percent < LOW_BATTERY_THRESHOLD
    ]
    maintenance = []
    for d in drones:
        if d.is_active and d.status == DroneStatus.MAINTENANCE:
            maintenance.append({"drone_id": d.id, "code": d.code, "name": d.name,
                                "reason": "Drone is in maintenance status"})
    overdue = (db.query(MaintenanceRecord)
               .filter(MaintenanceRecord.next_due_at.isnot(None),
                       MaintenanceRecord.next_due_at < now).all())
    by_id = {d.id: d for d in drones}
    for rec in overdue:
        d = by_id.get(rec.drone_id)
        if d and d.is_active:
            maintenance.append({
                "drone_id": d.id, "code": d.code, "name": d.name,
                "reason": f"Maintenance overdue since {rec.next_due_at.date().isoformat()}"})
    return {"low_battery": low_battery, "maintenance": maintenance,
            "low_battery_threshold_percent": LOW_BATTERY_THRESHOLD}

def _latest_assignment_drone(db: Session, mission_id: int) -> Drone | None:
    assignment = (db.query(MissionAssignment)
                  .filter(MissionAssignment.mission_id == mission_id)
                  .order_by(MissionAssignment.assigned_at.desc(),
                            MissionAssignment.id.desc()).first())
    return db.get(Drone, assignment.drone_id) if assignment else None

def dashboard_summary(db: Session) -> dict:
    drones = db.query(Drone).all()
    missions = db.query(Mission).all()
    fleet = _drone_counts(drones)
    recent = (db.query(Mission).order_by(Mission.created_at.desc(),
                                         Mission.id.desc()).limit(5).all())
    recent_out = []
    for m in recent:
        drone = _latest_assignment_drone(db, m.id)
        recent_out.append({
            "id": m.id, "title": m.title, "category": m.category,
            "status": m.status.value, "priority": m.priority,
            "drone_code": drone.code if drone else None,
            "created_at": m.created_at.isoformat() if m.created_at else None,
        })
    return {
        "generated_at": datetime.utcnow().isoformat(),
        "fleet": fleet,
        "fleet_utilization_percent": _pct(fleet["in_mission"], fleet["active_drones"]),
        "missions": _mission_counts(missions),
        "alerts": _alerts(db, drones),
        "recent_missions": recent_out,
        "scenarios": {
            "total_scenarios": db.query(Scenario).count(),
            "total_analysis_runs": db.query(ScenarioResult).count(),
        },
    }

def _filtered_missions(db: Session, date_from, date_to, drone_id,
                       category, status) -> list[Mission]:
    query = db.query(Mission)
    if date_from:
        query = query.filter(Mission.created_at >= date_from)
    if date_to:
        query = query.filter(Mission.created_at < date_to)
    if category:
        query = query.filter(Mission.category == category)
    if status:
        query = query.filter(Mission.status == MissionStatus(status))
    missions = query.all()
    if drone_id:
        assigned_ids = {a.mission_id for a in db.query(MissionAssignment)
                        .filter(MissionAssignment.drone_id == drone_id).all()}
        missions = [m for m in missions if m.id in assigned_ids]
    return missions

def analytics(db: Session, date_from=None, date_to=None, drone_id=None,
              category=None, status=None) -> dict:
    missions = _filtered_missions(db, date_from, date_to, drone_id,
                                  category, status)
    mission_ids = [m.id for m in missions]
    executions = (db.query(Execution)
                  .filter(Execution.mission_id.in_(mission_ids)).all()
                  if mission_ids else [])
    drones = db.query(Drone).all()

    exec_minutes = [(e.finished_at - e.started_at).total_seconds() / 60
                    for e in executions if e.finished_at and e.started_at]
    sched_minutes = [(m.scheduled_end - m.scheduled_start).total_seconds() / 60
                     for m in missions if m.scheduled_start and m.scheduled_end
                     and m.scheduled_end > m.scheduled_start]
    if exec_minutes:
        avg_duration, duration_source, samples = (
            round(sum(exec_minutes) / len(exec_minutes), 2),
            "finished executions (finished_at - started_at)", len(exec_minutes))
    elif sched_minutes:
        avg_duration, duration_source, samples = (
            round(sum(sched_minutes) / len(sched_minutes), 2),
            "scheduled windows (no finished executions yet)", len(sched_minutes))
    else:
        avg_duration, duration_source, samples = 0.0, "no duration data yet", 0

    battery_values = [e.battery_used_percent for e in executions
                      if e.battery_used_percent and e.battery_used_percent > 0]
    distances = [e.distance_km for e in executions if e.distance_km]

    by_category = []
    for cat in sorted({m.category for m in missions}):
        group = [m for m in missions if m.category == cat]
        counts = _mission_counts(group)
        by_category.append({"category": cat, "total": len(group),
                            "completed": counts["completed"],
                            "failed": counts["failed"],
                            "completion_percent": counts["completion_percent"]})

    assignments = (db.query(MissionAssignment)
                   .filter(MissionAssignment.mission_id.in_(mission_ids)).all()
                   if mission_ids else [])
    mission_by_id = {m.id: m for m in missions}
    per_drone = []
    for d in drones:
        drone_missions = {a.mission_id for a in assignments if a.drone_id == d.id}
        drone_execs = [e for e in executions if e.drone_id == d.id]
        drone_battery = [e.battery_used_percent for e in drone_execs
                         if e.battery_used_percent and e.battery_used_percent > 0]
        per_drone.append({
            "drone_id": d.id, "code": d.code, "name": d.name,
            "status": d.status.value, "is_active": d.is_active,
            "battery_percent": d.battery_percent,
            "assigned_missions": len(drone_missions),
            "completed_missions": sum(
                1 for mid in drone_missions
                if mission_by_id[mid].status == MissionStatus.COMPLETED),
            "executions": len(drone_execs),
            "avg_battery_used_percent": (
                round(sum(drone_battery) / len(drone_battery), 2)
                if drone_battery else 0.0),
            "total_distance_km": round(sum(e.distance_km or 0 for e in drone_execs), 2),
        })

    now = datetime.utcnow()
    maintenance_records = db.query(MaintenanceRecord).all()
    maintenance_summary = []
    for d in drones:
        records = [r for r in maintenance_records if r.drone_id == d.id]
        if not records:
            continue
        last = max(records, key=lambda r: r.performed_at)
        next_due = max((r.next_due_at for r in records if r.next_due_at),
                       default=None)
        maintenance_summary.append({
            "drone_id": d.id, "code": d.code, "name": d.name,
            "records": len(records),
            "last_performed_at": last.performed_at.isoformat(),
            "next_due_at": next_due.isoformat() if next_due else None,
            "overdue": bool(next_due and next_due < now),
        })

    return {
        "generated_at": datetime.utcnow().isoformat(),
        "filters": {
            "date_from": date_from.isoformat() if date_from else None,
            "date_to": date_to.isoformat() if date_to else None,
            "drone_id": drone_id, "category": category, "status": status,
        },
        "missions": _mission_counts(missions),
        "fleet": _drone_counts(drones),
        "average_duration_minutes": avg_duration,
        "duration_source": duration_source,
        "duration_samples": samples,
        "battery": {
            "executions_with_battery_data": len(battery_values),
            "avg_battery_used_percent": (
                round(sum(battery_values) / len(battery_values), 2)
                if battery_values else 0.0),
            "total_battery_used_percent": round(sum(battery_values), 2),
        },
        "distance": {
            "executions_with_distance": len(distances),
            "total_distance_km": round(sum(distances), 2),
            "avg_distance_km": (round(sum(distances) / len(distances), 2)
                                if distances else 0.0),
        },
        "by_category": by_category,
        "per_drone": per_drone,
        "maintenance": {
            "total_records": len(maintenance_records),
            "overdue_drones": sum(1 for m in maintenance_summary if m["overdue"]),
            "per_drone": maintenance_summary,
        },
    }

def build_pdf_report(db: Session, date_from=None, date_to=None, drone_id=None,
                     category=None, status=None) -> bytes:
    """Real PDF."""
    from reportlab.lib import colors
    from reportlab.lib.pagesizes import A4
    from reportlab.lib.styles import getSampleStyleSheet
    from reportlab.lib.units import mm
    from reportlab.platypus import (Paragraph, SimpleDocTemplate, Spacer,
                                    Table, TableStyle)

    summary = dashboard_summary(db)
    data = analytics(db, date_from, date_to, drone_id, category, status)
    drones = db.query(Drone).order_by(Drone.code).all()
    missions = _filtered_missions(db, date_from, date_to, drone_id,
                                  category, status)
    missions.sort(key=lambda m: (m.created_at or datetime.min, m.id),
                  reverse=True)

    styles = getSampleStyleSheet()
    buffer = io.BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=A4, topMargin=16 * mm,
                            bottomMargin=16 * mm, leftMargin=16 * mm,
                            rightMargin=16 * mm,
                            title="DroneOps Pakistan — Analytics Report")
    story = [
        Paragraph("DroneOps Pakistan — Analytics Report", styles["Title"]),
        Paragraph(
            "Intelligent Drone Mission Planning &amp; Execution Management "
            "System for the Pakistani Context. Civilian, simulation-only. "
            f"Generated {datetime.utcnow().strftime('%Y-%m-%d %H:%M')} UTC "
            "from live database records.", styles["Normal"]),
        Spacer(1, 6 * mm),
    ]

    def table(rows, widths=None):
        t = Table(rows, colWidths=widths, repeatRows=1)
        t.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#0e7490")),
            ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
            ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
            ("FONTSIZE", (0, 0), (-1, -1), 9),
            ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#cbd5e1")),
            ("ROWBACKGROUNDS", (0, 1), (-1, -1),
             [colors.white, colors.HexColor("#f1f5f9")]),
            ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ]))
        return t

    fleet, mcounts = summary["fleet"], data["missions"]
    story += [Paragraph("Summary", styles["Heading2"]), table([
        ["Metric", "Value"],
        ["Drones (total / active)", f"{fleet['total_drones']} / {fleet['active_drones']}"],
        ["Available / in mission / maintenance / inactive",
         f"{fleet['available']} / {fleet['in_mission']} / "
         f"{fleet['maintenance']} / {fleet['inactive']}"],
        ["Fleet utilization", f"{summary['fleet_utilization_percent']}%"],
        ["Missions (filtered)", str(mcounts["total_missions"])],
        ["Completed / failed", f"{mcounts['completed']} / {mcounts['failed']}"],
        ["Completion % (of finished)", f"{mcounts['completion_percent']}%"],
        ["Average duration", f"{data['average_duration_minutes']} min "
         f"({data['duration_source']}, {data['duration_samples']} samples)"],
        ["Avg battery used per execution",
         f"{data['battery']['avg_battery_used_percent']}% "
         f"({data['battery']['executions_with_battery_data']} executions)"],
        ["Total simulated distance", f"{data['distance']['total_distance_km']} km"],
        ["Scenario analysis runs", str(summary["scenarios"]["total_analysis_runs"])],
    ], widths=[75 * mm, 95 * mm]), Spacer(1, 5 * mm)]

    story += [Paragraph("Fleet", styles["Heading2"]), table(
        [["Code", "Name", "Status", "Battery", "Health", "Max flight"]] +
        [[d.code, d.name, d.status.value, f"{d.battery_percent:.0f}%",
          f"{d.battery_health:.0f}%", f"{d.max_flight_minutes:.0f} min"]
         for d in drones] or [["—", "No drones recorded", "", "", "", ""]]),
        Spacer(1, 5 * mm)]

    story += [Paragraph("Missions by category", styles["Heading2"]), table(
        [["Category", "Total", "Completed", "Failed", "Completion %"]] +
        [[c["category"], c["total"], c["completed"], c["failed"],
          f"{c['completion_percent']}%"] for c in data["by_category"]]
        or [["No missions match the filters", "", "", "", ""]]),
        Spacer(1, 5 * mm)]

    mission_rows = [["Title", "Category", "Status", "Priority", "Drone", "Created"]]
    for m in missions[:50]:
        drone = _latest_assignment_drone(db, m.id)
        mission_rows.append([
            m.title[:48], m.category, m.status.value, m.priority,
            drone.code if drone else "—",
            m.created_at.strftime("%Y-%m-%d") if m.created_at else "—"])
    if len(mission_rows) == 1:
        mission_rows.append(["No missions match the filters", "", "", "", "", ""])
    story += [Paragraph("Missions (latest 50, filtered)", styles["Heading2"]),
              table(mission_rows), Spacer(1, 5 * mm)]

    alerts = summary["alerts"]
    alert_rows = [["Type", "Drone", "Detail"]]
    alert_rows += [["Low battery", a["code"],
                    f"{a['battery_percent']:.0f}% (threshold "
                    f"{alerts['low_battery_threshold_percent']:.0f}%)"]
                   for a in alerts["low_battery"]]
    alert_rows += [["Maintenance", a["code"], a["reason"]]
                   for a in alerts["maintenance"]]
    if len(alert_rows) == 1:
        alert_rows.append(["—", "No active alerts", ""])
    story += [Paragraph("Alerts", styles["Heading2"]), table(alert_rows),
              Spacer(1, 5 * mm),
              Paragraph(
                  "Assumptions: completion % counts finished missions only; "
                  "duration source is stated in the summary; battery and "
                  "distance come from recorded executions. All flight is "
                  "simulated; no real drone is controlled.",
                  styles["Normal"])]
    doc.build(story)
    return buffer.getvalue()
