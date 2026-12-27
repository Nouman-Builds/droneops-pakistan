"""One-time delete access."""
from datetime import datetime

from sqlalchemy.orm import Session

from app.models.core import (
    AccessRequest, AuditLog, Defect, Drone, Role, Scenario, ScenarioLocation,
    TestCase, User, Waypoint,
)


class AccessError(Exception):
    pass


def _label(db: Session, resource_type: str, resource_id: int) -> str:
    checks = {
        "drone": (Drone, lambda x: f"{x.code} · {x.name}"),
        "waypoint": (Waypoint, lambda x: x.name or f"Waypoint {x.sequence}"),
        "scenario": (Scenario, lambda x: x.title),
        "scenario_location": (ScenarioLocation, lambda x: x.name),
        "test_case": (TestCase, lambda x: f"{x.code} · {x.title}"),
        "defect": (Defect, lambda x: f"{x.code} · {x.title}"),
    }
    if resource_type not in checks:
        raise AccessError(f"Unknown resource type: {resource_type}")
    model, fmt = checks[resource_type]
    obj = db.get(model, resource_id)
    if obj is None:
        raise AccessError("Resource not found")
    return fmt(obj)


def _audit(db, actor, action, req):
    db.add(AuditLog(user_id=actor.id, action=action, entity="access_requests",
                    entity_id=req.id,
                    details=f"{req.action} {req.resource_type} #{req.resource_id} {req.resource_label}"))


def to_out(req: AccessRequest) -> dict:
    return {
        "id": req.id, "requester_id": req.requester_id,
        "requester_name": req.requester.name if req.requester else "",
        "requester_email": req.requester.email if req.requester else "",
        "requester_role": req.requester.role.value if req.requester else "",
        "resource_type": req.resource_type, "resource_id": req.resource_id,
        "resource_label": req.resource_label, "action": req.action,
        "reason": req.reason, "status": req.status,
        "decided_by_id": req.decided_by_id, "decided_at": req.decided_at,
        "used_at": req.used_at, "created_at": req.created_at,
    }


def create_request(db, actor: User, resource_type: str, resource_id: int, reason: str):
    if actor.role == Role.ADMIN:
        raise AccessError("Administrators already have delete access")
    label = _label(db, resource_type, resource_id)
    existing = (db.query(AccessRequest)
                .filter(AccessRequest.requester_id == actor.id,
                        AccessRequest.resource_type == resource_type,
                        AccessRequest.resource_id == resource_id,
                        AccessRequest.action == "delete",
                        AccessRequest.status.in_(("pending", "approved")))
                .first())
    if existing:
        raise AccessError(f"A delete request for this item is already {existing.status}")
    req = AccessRequest(requester_id=actor.id, resource_type=resource_type,
                        resource_id=resource_id, resource_label=label,
                        action="delete", reason=(reason or "").strip())
    db.add(req)
    db.flush()
    _audit(db, actor, "access.delete.request", req)
    db.commit()
    db.refresh(req)
    return req


def list_requests(db, actor: User):
    q = db.query(AccessRequest)
    if actor.role != Role.ADMIN:
        q = q.filter(AccessRequest.requester_id == actor.id)
    rows = q.order_by(AccessRequest.created_at.desc(), AccessRequest.id.desc()).all()
    # Pending first for Admin.
    return sorted(rows, key=lambda r: (r.status != "pending", -r.id))


def decide(db, actor: User, request_id: int, approve: bool):
    req = db.get(AccessRequest, request_id)
    if req is None:
        raise AccessError("Access request not found")
    if req.status != "pending":
        raise AccessError(f"Access request is already {req.status}")
    req.status = "approved" if approve else "denied"
    req.decided_by_id = actor.id
    req.decided_at = datetime.utcnow()
    _audit(db, actor, "access.delete.approve" if approve else "access.delete.deny", req)
    db.commit()
    db.refresh(req)
    return req


def approved_grant(db, actor: User, resource_type: str, resource_id: int):
    """Grant check, no consume."""
    if actor.role == Role.ADMIN:
        return None
    return (db.query(AccessRequest)
            .filter(AccessRequest.requester_id == actor.id,
                    AccessRequest.resource_type == resource_type,
                    AccessRequest.resource_id == resource_id,
                    AccessRequest.action == "delete",
                    AccessRequest.status == "approved")
            .order_by(AccessRequest.id.desc()).first())


def require_delete(db, actor: User, resource_type: str, resource_id: int):
    """Admin or approved grant."""
    if actor.role == Role.ADMIN:
        return None
    grant = approved_grant(db, actor, resource_type, resource_id)
    if grant is None:
        raise AccessError(
            "Delete is Admin-only. Request one-time delete access from an administrator.")
    return grant


def consume_grant(db, actor: User, grant) -> None:
    """Auto-revoke after use."""
    if grant is None:
        return
    grant.status = "used"
    grant.used_at = datetime.utcnow()
    _audit(db, actor, "access.delete.used", grant)
    db.commit()
