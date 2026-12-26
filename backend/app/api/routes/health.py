from fastapi import APIRouter

router = APIRouter(tags=["health"])

@router.get("/health")
def health():
    return {"status": "ok", "service": "DroneOps Pakistan API", "version": "0.1.0"}
