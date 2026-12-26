from pydantic import BaseModel, Field

class RecommendationRequest(BaseModel):
    return_to_start: bool = True
    required_payload_kg: float = Field(default=0, ge=0, le=100)
