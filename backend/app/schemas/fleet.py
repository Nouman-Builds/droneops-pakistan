from datetime import datetime

from pydantic import BaseModel, Field

from app.models.core import DroneStatus

class DroneCreate(BaseModel):
    code: str = Field(min_length=2, max_length=30)
    name: str = Field(min_length=2, max_length=120)
    model: str = Field(default="", max_length=120)
    battery_percent: float = Field(default=100, ge=0, le=100)
    battery_health: float = Field(default=100, ge=0, le=100)
    max_flight_minutes: float = Field(default=40, gt=0, le=600)
    payload_capacity_kg: float = Field(default=2, ge=0, le=100)
    status: DroneStatus = DroneStatus.AVAILABLE

class DroneUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=2, max_length=120)
    model: str | None = Field(default=None, max_length=120)
    battery_percent: float | None = Field(default=None, ge=0, le=100)
    battery_health: float | None = Field(default=None, ge=0, le=100)
    max_flight_minutes: float | None = Field(default=None, gt=0, le=600)
    payload_capacity_kg: float | None = Field(default=None, ge=0, le=100)
    status: DroneStatus | None = None
    is_active: bool | None = None

class DroneOut(BaseModel):
    id: int
    code: str
    name: str
    model: str
    battery_percent: float
    battery_health: float
    max_flight_minutes: float
    payload_capacity_kg: float
    status: DroneStatus
    last_maintenance_date: datetime | None
    is_active: bool

    class Config:
        from_attributes = True

class MaintenanceCreate(BaseModel):
    description: str = Field(min_length=3, max_length=1000)
    next_due_at: datetime | None = None

class MaintenanceOut(BaseModel):
    id: int
    drone_id: int
    description: str
    performed_at: datetime
    next_due_at: datetime | None

    class Config:
        from_attributes = True
