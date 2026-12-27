from datetime import datetime
from pydantic import BaseModel, Field

class AccessRequestCreate(BaseModel):
    resource_type: str = Field(min_length=2, max_length=40)
    resource_id: int = Field(gt=0)
    reason: str = Field(default="", max_length=500)

class AccessRequestOut(BaseModel):
    id: int
    requester_id: int
    requester_name: str
    requester_email: str
    requester_role: str
    resource_type: str
    resource_id: int
    resource_label: str
    action: str
    reason: str
    status: str
    decided_by_id: int | None = None
    decided_at: datetime | None = None
    used_at: datetime | None = None
    created_at: datetime
