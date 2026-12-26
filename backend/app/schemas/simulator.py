from pydantic import BaseModel, Field

class SimulationStartRequest(BaseModel):
    return_to_start: bool = True

class SimulationProgressRequest(BaseModel):
    progress_percent: float = Field(ge=0, le=100)
    current_waypoint_index: int = Field(ge=0)
    battery_remaining_percent: float = Field(ge=0, le=100)

class SimulationCompleteRequest(BaseModel):
    battery_remaining_percent: float | None = Field(default=None, ge=0, le=100)

class SimulationAbortRequest(BaseModel):
    battery_remaining_percent: float | None = Field(default=None, ge=0, le=100)
    reason: str = Field(default="", max_length=500)
