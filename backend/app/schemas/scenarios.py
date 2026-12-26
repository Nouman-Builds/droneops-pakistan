from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field

Priority = Literal["low", "normal", "high", "critical"]

class ScenarioCreate(BaseModel):
    title: str = Field(min_length=3, max_length=200)
    description: str = Field(default="", max_length=2000)
    category: str = Field(default="flood_assessment", min_length=2, max_length=60)

class ScenarioUpdate(BaseModel):
    title: str | None = Field(default=None, min_length=3, max_length=200)
    description: str | None = Field(default=None, max_length=2000)
    category: str | None = Field(default=None, min_length=2, max_length=60)

class ScenarioOut(BaseModel):
    id: int
    title: str
    description: str
    category: str
    created_by_id: int | None
    created_at: datetime
    location_count: int = 0
    result_count: int = 0

    class Config:
        from_attributes = True

class LocationCreate(BaseModel):
    name: str = Field(min_length=2, max_length=160)
    latitude: float = Field(ge=-90, le=90)
    longitude: float = Field(ge=-180, le=180)
    priority: Priority = "normal"
    estimated_duration_minutes: float = Field(default=10, ge=0, le=600)

class LocationUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=2, max_length=160)
    latitude: float | None = Field(default=None, ge=-90, le=90)
    longitude: float | None = Field(default=None, ge=-180, le=180)
    priority: Priority | None = None
    estimated_duration_minutes: float | None = Field(default=None, ge=0, le=600)

class LocationOut(BaseModel):
    id: int
    scenario_id: int
    name: str
    latitude: float
    longitude: float
    priority: str
    estimated_duration_minutes: float

    class Config:
        from_attributes = True

class ParametersIn(BaseModel):
    battery_reserve_percent: float = Field(default=20, ge=0, le=90)
    required_payload_kg: float = Field(default=0, ge=0, le=100)
    speed_kmh: float = Field(default=45, gt=0, le=200)
    altitude_m: float = Field(default=120, gt=0, le=1000)
    base_name: str = Field(default="", max_length=160)
    base_latitude: float | None = Field(default=None, ge=-90, le=90)
    base_longitude: float | None = Field(default=None, ge=-180, le=180)
    notes: str = Field(default="", max_length=2000)
