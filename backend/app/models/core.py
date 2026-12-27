"""Core SQLAlchemy."""
from __future__ import annotations

import enum
from datetime import datetime

from sqlalchemy import (
    Boolean, CheckConstraint, DateTime, Enum, Float, ForeignKey, Integer,
    String, Text,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.session import Base

class Role(str, enum.Enum):
    ADMIN = "admin"
    PLANNER = "planner"
    OPERATOR = "operator"

class DroneStatus(str, enum.Enum):
    AVAILABLE = "available"
    IN_MISSION = "in_mission"
    MAINTENANCE = "maintenance"
    INACTIVE = "inactive"

class MissionStatus(str, enum.Enum):
    CREATED = "created"
    VALIDATED = "validated"
    ASSIGNED = "assigned"
    SCHEDULED = "scheduled"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"

MISSION_TRANSITIONS: dict[MissionStatus, set[MissionStatus]] = {
    MissionStatus.CREATED: {MissionStatus.VALIDATED, MissionStatus.CANCELLED},
    MissionStatus.VALIDATED: {MissionStatus.ASSIGNED, MissionStatus.CANCELLED},
    MissionStatus.ASSIGNED: {MissionStatus.SCHEDULED, MissionStatus.CANCELLED},
    MissionStatus.SCHEDULED: {MissionStatus.RUNNING, MissionStatus.CANCELLED},
    MissionStatus.RUNNING: {MissionStatus.COMPLETED, MissionStatus.FAILED},
    MissionStatus.COMPLETED: set(),
    MissionStatus.FAILED: set(),
    MissionStatus.CANCELLED: set(),
}

def utcnow() -> datetime:
    return datetime.utcnow()

class User(Base):
    __tablename__ = "users"
    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(120))
    email: Mapped[str] = mapped_column(String(255), unique=True, index=True)
    password_hash: Mapped[str] = mapped_column(String(255))
    role: Mapped[Role] = mapped_column(Enum(Role), default=Role.OPERATOR)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow)

class PasswordResetCode(Base):
    __tablename__ = "password_reset_codes"
    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), index=True)
    code_hash: Mapped[str] = mapped_column(String(255))
    expires_at: Mapped[datetime] = mapped_column(DateTime)
    attempts: Mapped[int] = mapped_column(Integer, default=0)
    used_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow)

class AccessRequest(Base):
    __tablename__ = "access_requests"
    id: Mapped[int] = mapped_column(primary_key=True)
    requester_id: Mapped[int] = mapped_column(ForeignKey("users.id"), index=True)
    resource_type: Mapped[str] = mapped_column(String(40), index=True)
    resource_id: Mapped[int] = mapped_column(Integer, index=True)
    resource_label: Mapped[str] = mapped_column(String(240), default="")
    action: Mapped[str] = mapped_column(String(20), default="delete")
    reason: Mapped[str] = mapped_column(Text, default="")
    status: Mapped[str] = mapped_column(String(20), default="pending", index=True)
    decided_by_id: Mapped[int | None] = mapped_column(ForeignKey("users.id"), nullable=True)
    decided_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    used_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow)
    requester = relationship("User", foreign_keys=[requester_id])

class Drone(Base):
    __tablename__ = "drones"
    __table_args__ = (
        CheckConstraint("battery_percent BETWEEN 0 AND 100", name="ck_drone_battery"),
        CheckConstraint("battery_health BETWEEN 0 AND 100", name="ck_drone_health"),
        CheckConstraint("max_flight_minutes > 0", name="ck_drone_duration"),
        CheckConstraint("payload_capacity_kg >= 0", name="ck_drone_payload"),
    )
    id: Mapped[int] = mapped_column(primary_key=True)
    code: Mapped[str] = mapped_column(String(30), unique=True, index=True)
    name: Mapped[str] = mapped_column(String(120))
    model: Mapped[str] = mapped_column(String(120), default="")
    battery_percent: Mapped[float] = mapped_column(Float, default=100)
    battery_health: Mapped[float] = mapped_column(Float, default=100)
    max_flight_minutes: Mapped[float] = mapped_column(Float, default=40)
    payload_capacity_kg: Mapped[float] = mapped_column(Float, default=2)
    status: Mapped[DroneStatus] = mapped_column(Enum(DroneStatus), default=DroneStatus.AVAILABLE)
    last_maintenance_date: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow)

    maintenance_records = relationship("MaintenanceRecord", back_populates="drone")

class MaintenanceRecord(Base):
    __tablename__ = "maintenance_records"
    id: Mapped[int] = mapped_column(primary_key=True)
    drone_id: Mapped[int] = mapped_column(ForeignKey("drones.id"), index=True)
    description: Mapped[str] = mapped_column(Text, default="")
    performed_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow)
    next_due_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    drone = relationship("Drone", back_populates="maintenance_records")

class Mission(Base):
    __tablename__ = "missions"
    __table_args__ = (
        CheckConstraint("battery_reserve_percent BETWEEN 0 AND 90", name="ck_mission_reserve"),
        CheckConstraint("altitude_m > 0", name="ck_mission_altitude"),
        CheckConstraint("speed_kmh > 0", name="ck_mission_speed"),
    )
    id: Mapped[int] = mapped_column(primary_key=True)
    title: Mapped[str] = mapped_column(String(200))
    category: Mapped[str] = mapped_column(String(60), index=True)
    description: Mapped[str] = mapped_column(Text, default="")
    status: Mapped[MissionStatus] = mapped_column(Enum(MissionStatus), default=MissionStatus.CREATED, index=True)
    priority: Mapped[str] = mapped_column(String(20), default="normal")
    altitude_m: Mapped[float] = mapped_column(Float, default=120)
    speed_kmh: Mapped[float] = mapped_column(Float, default=45)
    battery_reserve_percent: Mapped[float] = mapped_column(Float, default=20)
    scheduled_start: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    scheduled_end: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    created_by_id: Mapped[int | None] = mapped_column(ForeignKey("users.id"), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow)
    waypoints = relationship("Waypoint", back_populates="mission",
                             cascade="all, delete-orphan", order_by="Waypoint.sequence")

class Waypoint(Base):
    __tablename__ = "waypoints"
    __table_args__ = (
        CheckConstraint("latitude BETWEEN -90 AND 90", name="ck_wp_lat"),
        CheckConstraint("longitude BETWEEN -180 AND 180", name="ck_wp_lng"),
    )
    id: Mapped[int] = mapped_column(primary_key=True)
    mission_id: Mapped[int] = mapped_column(ForeignKey("missions.id"), index=True)
    sequence: Mapped[int] = mapped_column(Integer)
    name: Mapped[str] = mapped_column(String(160), default="")
    latitude: Mapped[float] = mapped_column(Float)
    longitude: Mapped[float] = mapped_column(Float)
    mission = relationship("Mission", back_populates="waypoints")

class MissionAssignment(Base):
    __tablename__ = "mission_assignments"
    id: Mapped[int] = mapped_column(primary_key=True)
    mission_id: Mapped[int] = mapped_column(ForeignKey("missions.id"), index=True)
    drone_id: Mapped[int] = mapped_column(ForeignKey("drones.id"), index=True)
    operator_id: Mapped[int | None] = mapped_column(ForeignKey("users.id"), nullable=True)
    assigned_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow)

class Execution(Base):
    __tablename__ = "executions"
    id: Mapped[int] = mapped_column(primary_key=True)
    mission_id: Mapped[int] = mapped_column(ForeignKey("missions.id"), index=True)
    drone_id: Mapped[int | None] = mapped_column(ForeignKey("drones.id"), nullable=True)
    started_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow)
    finished_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    result: Mapped[str] = mapped_column(String(30), default="running")
    battery_used_percent: Mapped[float] = mapped_column(Float, default=0)
    distance_km: Mapped[float] = mapped_column(Float, default=0)
    notes: Mapped[str] = mapped_column(Text, default="")

class MissionEvent(Base):
    __tablename__ = "mission_events"
    id: Mapped[int] = mapped_column(primary_key=True)
    mission_id: Mapped[int] = mapped_column(ForeignKey("missions.id"), index=True)
    event_type: Mapped[str] = mapped_column(String(60))
    message: Mapped[str] = mapped_column(Text, default="")
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow)

class Scenario(Base):
    __tablename__ = "scenarios"
    id: Mapped[int] = mapped_column(primary_key=True)
    title: Mapped[str] = mapped_column(String(200))
    description: Mapped[str] = mapped_column(Text, default="")
    category: Mapped[str] = mapped_column(String(60), index=True)
    created_by_id: Mapped[int | None] = mapped_column(ForeignKey("users.id"), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow)
    locations = relationship("ScenarioLocation", back_populates="scenario",
                             cascade="all, delete-orphan")
    results = relationship("ScenarioResult", back_populates="scenario",
                           cascade="all, delete-orphan")

class ScenarioLocation(Base):
    __tablename__ = "scenario_locations"
    __table_args__ = (
        CheckConstraint("latitude BETWEEN -90 AND 90", name="ck_sloc_lat"),
        CheckConstraint("longitude BETWEEN -180 AND 180", name="ck_sloc_lng"),
    )
    id: Mapped[int] = mapped_column(primary_key=True)
    scenario_id: Mapped[int] = mapped_column(ForeignKey("scenarios.id"), index=True)
    name: Mapped[str] = mapped_column(String(160))
    latitude: Mapped[float] = mapped_column(Float)
    longitude: Mapped[float] = mapped_column(Float)
    priority: Mapped[str] = mapped_column(String(20), default="normal")
    estimated_duration_minutes: Mapped[float] = mapped_column(Float, default=20)
    scenario = relationship("Scenario", back_populates="locations")

class ScenarioParameter(Base):
    __tablename__ = "scenario_parameters"
    id: Mapped[int] = mapped_column(primary_key=True)
    scenario_id: Mapped[int] = mapped_column(ForeignKey("scenarios.id"), index=True)
    battery_reserve_percent: Mapped[float] = mapped_column(Float, default=20)
    constraints: Mapped[str] = mapped_column(Text, default="")

class ScenarioResult(Base):
    __tablename__ = "scenario_results"
    id: Mapped[int] = mapped_column(primary_key=True)
    scenario_id: Mapped[int] = mapped_column(ForeignKey("scenarios.id"), index=True)
    summary: Mapped[str] = mapped_column(Text, default="")
    covered_locations: Mapped[int] = mapped_column(Integer, default=0)
    uncovered_locations: Mapped[int] = mapped_column(Integer, default=0)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow)
    scenario = relationship("Scenario", back_populates="results")
    assignments = relationship("ScenarioAssignment", back_populates="result",
                               cascade="all, delete-orphan")

class ScenarioAssignment(Base):
    __tablename__ = "scenario_assignments"
    id: Mapped[int] = mapped_column(primary_key=True)
    result_id: Mapped[int] = mapped_column(ForeignKey("scenario_results.id"), index=True)
    location_id: Mapped[int | None] = mapped_column(ForeignKey("scenario_locations.id"), nullable=True)
    drone_id: Mapped[int | None] = mapped_column(ForeignKey("drones.id"), nullable=True)
    feasible: Mapped[bool] = mapped_column(Boolean, default=False)
    explanation: Mapped[str] = mapped_column(Text, default="")
    estimated_battery_use_percent: Mapped[float] = mapped_column(Float, default=0)
    result = relationship("ScenarioResult", back_populates="assignments")

class AuditLog(Base):
    __tablename__ = "audit_logs"
    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int | None] = mapped_column(ForeignKey("users.id"), nullable=True)
    action: Mapped[str] = mapped_column(String(120))
    entity: Mapped[str] = mapped_column(String(80), default="")
    entity_id: Mapped[int | None] = mapped_column(Integer, nullable=True)
    details: Mapped[str] = mapped_column(Text, default="")
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow)

class TestCase(Base):
    __tablename__ = "test_cases"
    id: Mapped[int] = mapped_column(primary_key=True)
    code: Mapped[str] = mapped_column(String(30), unique=True, index=True)
    title: Mapped[str] = mapped_column(String(240))
    requirement_ref: Mapped[str] = mapped_column(String(60), default="")
    module: Mapped[str] = mapped_column(String(80), default="")
    preconditions: Mapped[str] = mapped_column(Text, default="")
    steps: Mapped[str] = mapped_column(Text, default="")
    expected_result: Mapped[str] = mapped_column(Text, default="")
    actual_result: Mapped[str] = mapped_column(Text, default="")
    status: Mapped[str] = mapped_column(String(20), default="not_run")
    source: Mapped[str] = mapped_column(String(20), default="manual")
    priority: Mapped[str] = mapped_column(String(20), default="normal")
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow)

class TestRun(Base):
    __tablename__ = "test_runs"
    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(160))
    source: Mapped[str] = mapped_column(String(20), default="manual")
    total: Mapped[int] = mapped_column(Integer, default=0)
    passed: Mapped[int] = mapped_column(Integer, default=0)
    failed: Mapped[int] = mapped_column(Integer, default=0)
    blocked: Mapped[int] = mapped_column(Integer, default=0)
    executed_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow)
    test_case_id: Mapped[int | None] = mapped_column(ForeignKey("test_cases.id"), nullable=True, index=True)
    status: Mapped[str] = mapped_column(String(20), default="")
    actual_result: Mapped[str] = mapped_column(Text, default="")
    executed_by: Mapped[str] = mapped_column(String(160), default="")

class Defect(Base):
    __tablename__ = "defects"
    id: Mapped[int] = mapped_column(primary_key=True)
    code: Mapped[str] = mapped_column(String(30), unique=True, index=True)
    title: Mapped[str] = mapped_column(String(240))
    description: Mapped[str] = mapped_column(Text, default="")
    severity: Mapped[str] = mapped_column(String(20), default="medium")
    status: Mapped[str] = mapped_column(String(20), default="open")
    test_case_id: Mapped[int | None] = mapped_column(ForeignKey("test_cases.id"), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow)
    resolved_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    found_in: Mapped[str] = mapped_column(String(160), default="")
    root_cause: Mapped[str] = mapped_column(Text, default="")
    fix: Mapped[str] = mapped_column(Text, default="")
