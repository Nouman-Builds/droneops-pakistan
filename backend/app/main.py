"""DroneOps Pakistan."""
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.routes import access, analytics, auth, fleet, health, missions, planner, quality, recommendation, scenarios, simulator
from app.core.config import settings
from app.db.session import Base, SessionLocal, engine, ensure_added_columns
from app import models

try:
    Base.metadata.create_all(bind=engine)
    ensure_added_columns()
except Exception as exc:
    print(f"DB init failed (check DATABASE_URL): {exc}", flush=True)

try:
    from app.services.quality_service import seed_quality
    _db = SessionLocal()
    try:
        seed_quality(_db)
    finally:
        _db.close()
except Exception:
    pass

app = FastAPI(
    title="DroneOps Pakistan API",
    description="Civilian drone fleet & mission management (simulation only).",
    version="0.1.0",
)
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
app.include_router(health.router, prefix="/api")
app.include_router(auth.router, prefix="/api")
app.include_router(access.router, prefix="/api")
app.include_router(fleet.router, prefix="/api")
app.include_router(missions.router, prefix="/api")
app.include_router(planner.router, prefix="/api")
app.include_router(recommendation.router, prefix="/api")
app.include_router(scenarios.router, prefix="/api")
app.include_router(simulator.router, prefix="/api")
app.include_router(analytics.router, prefix="/api")
app.include_router(quality.router, prefix="/api")

@app.get("/")
@app.get("/health")
def root_health():
    """Health check."""
    return {"status": "ok", "service": "DroneOps Pakistan API", "version": "0.1.0"}
