from pydantic import BaseModel, Field

class WaypointCreate(BaseModel):
    name: str = Field(default="", max_length=160)
    latitude: float = Field(ge=-90, le=90)
    longitude: float = Field(ge=-180, le=180)

class WaypointUpdate(BaseModel):
    name: str | None = Field(default=None, max_length=160)
    latitude: float | None = Field(default=None, ge=-90, le=90)
    longitude: float | None = Field(default=None, ge=-180, le=180)

class WaypointOut(BaseModel):
    id: int
    mission_id: int
    sequence: int
    name: str
    latitude: float
    longitude: float

    class Config:
        from_attributes = True

class ReorderRequest(BaseModel):
    ordered_ids: list[int]

class PlanRequest(BaseModel):
    drone_id: int | None = None
    return_to_start: bool = True
