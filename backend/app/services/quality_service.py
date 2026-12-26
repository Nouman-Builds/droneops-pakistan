"""Quality Assurance."""
from datetime import datetime

from sqlalchemy.orm import Session

from app.models.core import AuditLog, Defect, TestCase, TestRun, User
from app.schemas.quality import (
    DefectCreate, DefectUpdate, TestCaseCreate, TestCaseUpdate, TestRunCreate,
)

class QualityError(Exception):
    """QA error."""

def _audit(db: Session, actor: User | None, action: str, entity: str,
           entity_id: int, details: str) -> None:
    """Audit log."""
    db.add(AuditLog(user_id=actor.id if actor else None, action=action,
                    entity=entity, entity_id=entity_id, details=details))

# Test Cases
def list_test_cases(db: Session, source: str | None = None,
                    module: str | None = None) -> list[dict]:
    q = db.query(TestCase)
    if source:
        q = q.filter(TestCase.source == source)
    if module:
        q = q.filter(TestCase.module == module)
    cases = q.order_by(TestCase.code).all()
    counts: dict[int, int] = {}
    for (tc_id,) in db.query(TestRun.test_case_id).filter(
            TestRun.test_case_id.isnot(None)).all():
        counts[tc_id] = counts.get(tc_id, 0) + 1
    return [{**{c.name: getattr(tc, c.name) for c in TestCase.__table__.columns},
             "run_count": counts.get(tc.id, 0)} for tc in cases]

def get_test_case(db: Session, case_id: int) -> TestCase:
    tc = db.get(TestCase, case_id)
    if tc is None:
        raise QualityError("Test case not found")
    return tc

def create_test_case(db: Session, data: TestCaseCreate, actor: User) -> TestCase:
    code = data.code.strip().upper()
    if db.query(TestCase).filter(TestCase.code == code).first():
        raise QualityError(f"A test case with code {code} already exists")
    tc = TestCase(**{**data.model_dump(), "code": code})
    db.add(tc)
    db.flush()
    _audit(db, actor, "quality.test_case.create", "test_cases", tc.id,
           f"Created {tc.code} ({tc.source}) {tc.title}")
    db.commit()
    db.refresh(tc)
    return tc

def update_test_case(db: Session, case_id: int, data: TestCaseUpdate,
                     actor: User) -> TestCase:
    tc = get_test_case(db, case_id)
    for field, value in data.model_dump(exclude_unset=True).items():
        setattr(tc, field, value)
    _audit(db, actor, "quality.test_case.update", "test_cases", tc.id,
           f"Updated {tc.code}")
    db.commit()
    db.refresh(tc)
    return tc

def delete_test_case(db: Session, case_id: int, actor: User) -> None:
    tc = get_test_case(db, case_id)
    if db.query(TestRun).filter(TestRun.test_case_id == tc.id).first():
        raise QualityError(
            "Test case has recorded runs and cannot be deleted; "
            "execution history is preserved")
    _audit(db, actor, "quality.test_case.delete", "test_cases", tc.id,
           f"Deleted {tc.code}")
    db.delete(tc)
    db.commit()

# Test Runs
def record_run(db: Session, case_id: int, data: TestRunCreate,
               actor: User) -> TestRun:
    tc = get_test_case(db, case_id)
    run = TestRun(
        name=f"{tc.code} execution",
        test_case_id=tc.id,
        source=data.source or tc.source,
        status=data.status,
        actual_result=data.actual_result,
        executed_by=actor.name,
        total=1,
        passed=1 if data.status == "passed" else 0,
        failed=1 if data.status == "failed" else 0,
        blocked=1 if data.status == "blocked" else 0,
    )
    db.add(run)
    tc.status = data.status
    tc.actual_result = data.actual_result
    db.flush()
    _audit(db, actor, "quality.test_run.record", "test_runs", run.id,
           f"{tc.code} -> {data.status} ({run.source})")
    db.commit()
    db.refresh(run)
    return run

def list_runs(db: Session, source: str | None = None,
              test_case_id: int | None = None) -> list[dict]:
    q = db.query(TestRun)
    if source:
        q = q.filter(TestRun.source == source)
    if test_case_id:
        q = q.filter(TestRun.test_case_id == test_case_id)
    runs = q.order_by(TestRun.executed_at.desc(), TestRun.id.desc()).all()
    codes = {tc.id: tc.code for tc in db.query(TestCase).all()}
    return [{**{c.name: getattr(r, c.name) for c in TestRun.__table__.columns},
             "test_case_code": codes.get(r.test_case_id, "")} for r in runs]

# Defects
def list_defects(db: Session, status: str | None = None,
                 severity: str | None = None) -> list[Defect]:
    q = db.query(Defect)
    if status:
        q = q.filter(Defect.status == status)
    if severity:
        q = q.filter(Defect.severity == severity)
    return q.order_by(Defect.code).all()

def get_defect(db: Session, defect_id: int) -> Defect:
    d = db.get(Defect, defect_id)
    if d is None:
        raise QualityError("Defect not found")
    return d

def create_defect(db: Session, data: DefectCreate, actor: User) -> Defect:
    code = data.code.strip().upper()
    if db.query(Defect).filter(Defect.code == code).first():
        raise QualityError(f"A defect with code {code} already exists")
    if data.test_case_id and not db.get(TestCase, data.test_case_id):
        raise QualityError("Linked test case not found")
    d = Defect(**{**data.model_dump(), "code": code})
    if d.status in ("fixed", "closed"):
        d.resolved_at = datetime.utcnow()
    db.add(d)
    db.flush()
    _audit(db, actor, "quality.defect.create", "defects", d.id,
           f"Created {d.code} ({d.severity}/{d.status}) {d.title}")
    db.commit()
    db.refresh(d)
    return d

def update_defect(db: Session, defect_id: int, data: DefectUpdate,
                  actor: User) -> Defect:
    d = get_defect(db, defect_id)
    changes = data.model_dump(exclude_unset=True)
    if changes.get("test_case_id") and not db.get(TestCase, changes["test_case_id"]):
        raise QualityError("Linked test case not found")
    for field, value in changes.items():
        setattr(d, field, value)
    if d.status in ("fixed", "closed") and d.resolved_at is None:
        d.resolved_at = datetime.utcnow()
    if d.status in ("open", "reopened"):
        d.resolved_at = None
    _audit(db, actor, "quality.defect.update", "defects", d.id,
           f"Updated {d.code} -> {d.status}")
    db.commit()
    db.refresh(d)
    return d

def delete_defect(db: Session, defect_id: int, actor: User) -> None:
    d = get_defect(db, defect_id)
    _audit(db, actor, "quality.defect.delete", "defects", d.id,
           f"Deleted {d.code}")
    db.delete(d)
    db.commit()

# Metrics
def _pass_rate(passed: int, failed: int) -> float:
    executed = passed + failed
    return round(passed / executed * 100, 2) if executed else 0.0

def metrics(db: Session) -> dict:
    cases = db.query(TestCase).all()
    runs = db.query(TestRun).all()
    defects = db.query(Defect).all()

    def run_counts(source: str | None) -> dict:
        subset = [r for r in runs if source is None or r.source == source]
        passed = sum(1 for r in subset if r.status == "passed")
        failed = sum(1 for r in subset if r.status == "failed")
        blocked = sum(1 for r in subset if r.status == "blocked")
        return {"total_runs": len(subset), "passed": passed, "failed": failed,
                "blocked": blocked, "pass_rate_percent": _pass_rate(passed, failed)}

    refs = sorted({tc.requirement_ref for tc in cases if tc.requirement_ref})
    with_ref = sum(1 for tc in cases if tc.requirement_ref)
    closed = sum(1 for d in defects if d.status == "closed")
    return {
        "test_cases": {
            "total": len(cases),
            "manual": sum(1 for tc in cases if tc.source == "manual"),
            "automated": sum(1 for tc in cases if tc.source == "automated"),
            "by_status": {s: sum(1 for tc in cases if tc.status == s)
                          for s in ("passed", "failed", "blocked", "not_run")},
        },
        "runs": run_counts(None),
        "runs_by_source": {"manual": run_counts("manual"),
                           "automated": run_counts("automated")},
        "defects": {
            "total": len(defects),
            "by_status": {s: sum(1 for d in defects if d.status == s)
                          for s in ("open", "fixed", "closed", "reopened")},
            "by_severity": {s: sum(1 for d in defects if d.severity == s)
                            for s in ("critical", "major", "minor", "trivial")},
            "open_critical": sum(1 for d in defects
                                 if d.severity == "critical"
                                 and d.status in ("open", "reopened")),
            "closure_rate_percent": round(closed / len(defects) * 100, 2)
            if defects else 0.0,
        },
        "requirement_coverage": {
            "refs_covered": refs,
            "test_cases_with_ref": with_ref,
            "percent": round(with_ref / len(cases) * 100, 2) if cases else 0.0,
        },
    }

# Seed
_SEED_DEFECTS = [
    ("DEF-001", "Flood template route needed 137% battery", "major",
     "Early prototype mission templates (unit test)",
     "Template data was never checked against the battery model.",
     "Template corrected; battery feasibility is calculated, not assumed."),
    ("DEF-002", "No-map fallback froze dashboard when Leaflet CDN failed",
     "major", "Early prototype dashboard",
     "Fallback path was written but never exercised; a method was missing.",
     "Fallback completed and tested with the map library unavailable."),
    ("DEF-003", "In-mission drone (D-03 Hadi) could be assigned to another mission",
     "critical", "Mission Management — user testing",
     "Assignment checked maintenance/overlap but not current drone status.",
     "Only available drones can be assigned; others rejected with a reason. "
     "Regression test added; verified on Nouman's laptop 2026-12-19."),
    ("DEF-004", "Drone Fleet status never synced with mission Start/Complete",
     "major", "Fleet vs Mission lifecycle",
     "Mission transitions did not update the drone record.",
     "Start sets drone in_mission; Complete/Failed returns it to available; "
     "maintenance drone cannot start. Regression test added."),
    ("DEF-005", "Mission Planner placeholder always rendered — route never wired",
     "critical", "Map Planner routing — user testing",
     "PlannerPage was imported but its route was never wired in App.jsx.",
     "Route wired; verified by Nouman's screenshot 2026-12-20 "
     "(GO feasible 11.652 km / 15.54 min)."),
    ("DEF-006", "In-mission drone could Calculate in Planner with no warning",
     "minor", "Mission Planner — user testing",
     "What-if calculation was correct but the UI never explained the drone "
     "was unavailable for assignment.",
     "Amber what-if warning for non-available drones; regression tests added; "
     "verified on Nouman's laptop 2026-12-22."),
]

_SEED_SUITES = [
    ("TC-AUTO-HEALTH", "Health endpoint suite", "Health", 1),
    ("TC-AUTO-AUTH", "Auth & RBAC suite", "Auth/RBAC", 6),
    ("TC-AUTO-FLEET", "Fleet Management suite", "Fleet", 6),
    ("TC-AUTO-MISSIONS", "Mission lifecycle & assignment suite", "Missions", 8),
    ("TC-AUTO-PLANNER", "Map Planner & battery engine suite", "Planner", 7),
    ("TC-AUTO-RECOMMEND", "Recommendation engine suite", "Recommendation", 7),
    ("TC-AUTO-SCENARIO", "Scenario Lab suite", "Scenario Lab", 6),
    ("TC-AUTO-SIMULATOR", "Flight Simulator suite", "Simulator", 4),
    ("TC-AUTO-ANALYTICS", "Dashboard/Analytics/PDF suite", "Analytics", 6),
]
_SEED_RUN_DATE = datetime(2026, 12, 22, 23, 36)

def seed_quality(db: Session) -> dict:
    """Seed data."""
    created = {"test_cases": 0, "test_runs": 0, "defects": 0}
    for code, title, severity, found_in, root_cause, fix in _SEED_DEFECTS:
        existing = db.query(Defect).filter(Defect.code == code).first()
        if existing and "Step " in (existing.found_in or ""):
            existing.found_in = found_in
        if existing and "Step " in (existing.fix or ""):
            existing.fix = fix
        if not existing:
            db.add(Defect(code=code, title=title, severity=severity,
                          status="closed", found_in=found_in,
                          root_cause=root_cause, fix=fix,
                          description="Recorded from docs/sqe/DEFECT-REGISTER.md "
                                      "(real defect found during development).",
                          resolved_at=_SEED_RUN_DATE))
            created["defects"] += 1
    for code, title, module, count in _SEED_SUITES:
        tc = db.query(TestCase).filter(TestCase.code == code).first()
        if tc is None:
            tc = TestCase(
                code=code, title=title, module=module,
                requirement_ref=f"REQ-{module.upper().replace(' ', '-')}",
                preconditions="Backend test database seeded with demo users.",
                steps=f"python -m pytest backend/tests (suite file for {module})",
                expected_result=f"All {count} tests in the suite pass.",
                actual_result=f"{count} passed in the recorded full-suite run "
                              "of 2026-12-22 (51 passed, 90% coverage on "
                              "Nouman's laptop).",
                status="passed", source="automated", priority="high")
            db.add(tc)
            db.flush()
            created["test_cases"] += 1
        if not db.query(TestRun).filter(TestRun.test_case_id == tc.id).first():
            db.add(TestRun(
                name=f"{code} recorded automated run", test_case_id=tc.id,
                source="automated", status="passed",
                actual_result=f"{count} passed (suite-level result recorded "
                              "2026-12-22; full suite 51 passed, 90% coverage).",
                executed_by="pytest (recorded 2026-12-22)",
                executed_at=_SEED_RUN_DATE,
                total=count, passed=count, failed=0, blocked=0))
            created["test_runs"] += 1
    if any(created.values()):
        _audit(db, None, "quality.seed", "quality", None,
               f"Seeded real QA history: {created}")
    db.commit()
    return created
