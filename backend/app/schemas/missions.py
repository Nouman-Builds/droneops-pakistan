from datetime import datetime
from enum import Enum

from pydantic import BaseModel, Field

from app.models.core import MissionStatus

class MissionCategory(str, Enum):
    AGRICULTURE = "agriculture"
    FLOOD = "flood_assessment"
    INFRASTRUCTURE = "infrastructure_inspection"
    ENVIRONMENT = "environmental_monitoring"
    SEARCH_RESCUE = "search_and_rescue"

class Priority(str, Enum):
    LOW = "low"
    NORMAL = "normal"
    HIGH = "high"
    CRITICAL = "critical"

class MissionCreate(BaseModel):
    title: str = Field(min_length=3, max_length=200)
    category: MissionCategory
    description: str = Field(default="", max_length=2000)
    priority: Priority = Priority.NORMAL
    altitude_m: float = Field(default=120, gt=0, le=500)
    speed_kmh: float = Field(default=45, gt=0, le=200)
    battery_reserve_percent: float = Field(default=20, ge=0, le=90)
    scheduled_start: datetime | None = None
    scheduled_end: datetime | None = None

class MissionUpdate(BaseModel):
    title: str | None = Field(default=None, min_length=3, max_length=200)
    category: MissionCategory | None = None
    description: str | None = Field(default=None, max_length=2000)
    priority: Priority | None = None
    altitude_m: float | None = Field(default=None, gt=0, le=500)
    speed_kmh: float | None = Field(default=None, gt=0, le=200)
    battery_reserve_percent: float | None = Field(default=None, ge=0, le=90)
    scheduled_start: datetime | None = None
    scheduled_end: datetime | None = None

class AssignRequest(BaseModel):
    drone_id: int
    operator_id: int | None = None

class TransitionRequest(BaseModel):
    to_status: MissionStatus

class MissionOut(BaseModel):
    id: int
    title: str
    category: str
    description: str
    status: MissionStatus
    priority: str
    altitude_m: float
    speed_kmh: float
    battery_reserve_percent: float
    scheduled_start: datetime | None
    scheduled_end: datetime | None
    created_by_id: int | None
    created_at: datetime
    drone_id: int | None = None
    drone_code: str | None = None
    operator_id: int | None = None
    operator_name: str | None = None
    waypoint_count: int = 0

    class Config:
        from_attributes = True
