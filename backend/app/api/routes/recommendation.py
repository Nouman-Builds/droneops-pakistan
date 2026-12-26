from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.db.session import get_db
from app.models.core import User
from app.schemas.recommendation import RecommendationRequest
from app.services import recommendation_service
from app.services.mission_service import MissionError

router = APIRouter(tags=["recommendation"])

@router.post("/missions/{mission_id}/recommendations")
def recommend(mission_id: int, data: RecommendationRequest,
              db: Session = Depends(get_db),
              _: User = Depends(get_current_user)):
    """Drone ranking."""
    try:
        return recommendation_service.recommend_drones(
            db, mission_id, data.return_to_start, data.required_payload_kg)
    except MissionError as exc:
        code = (status.HTTP_404_NOT_FOUND if "not found" in str(exc)
                else status.HTTP_409_CONFLICT)
        raise HTTPException(code, str(exc))
