"""Analytics routes."""
from datetime import datetime, timedelta

from fastapi import APIRouter, Depends, HTTPException, Query, Response, status
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.db.session import get_db
from app.models.core import MissionStatus, User
from app.services import analytics_service

router = APIRouter(tags=["analytics"])

def _parse_range(date_from: str | None, date_to: str | None):
    """Date parsing."""
    def parse(value, end=False):
        if not value:
            return None
        try:
            if len(value) == 10:
                day = datetime.strptime(value, "%Y-%m-%d")
                return day + timedelta(days=1) if end else day
            return datetime.fromisoformat(value)
        except ValueError:
            raise HTTPException(status.HTTP_422_UNPROCESSABLE_ENTITY,
                                f"Invalid date: {value}")
    return parse(date_from), parse(date_to, end=True)

def _validate_status(status_value: str | None):
    if status_value and status_value not in {s.value for s in MissionStatus}:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_ENTITY,
                            f"Unknown mission status: {status_value}")
    return status_value

@router.get("/analytics/dashboard")
def dashboard(db: Session = Depends(get_db),
              _: User = Depends(get_current_user)):
    return analytics_service.dashboard_summary(db)

@router.get("/analytics")
def analytics(date_from: str | None = Query(None),
              date_to: str | None = Query(None),
              drone_id: int | None = Query(None),
              category: str | None = Query(None),
              status: str | None = Query(None),
              db: Session = Depends(get_db),
              _: User = Depends(get_current_user)):
    start, end = _parse_range(date_from, date_to)
    return analytics_service.analytics(
        db, start, end, drone_id, category, _validate_status(status))

@router.get("/analytics/report.pdf")
def report_pdf(date_from: str | None = Query(None),
               date_to: str | None = Query(None),
               drone_id: int | None = Query(None),
               category: str | None = Query(None),
               status: str | None = Query(None),
               db: Session = Depends(get_db),
               _: User = Depends(get_current_user)):
    start, end = _parse_range(date_from, date_to)
    pdf = analytics_service.build_pdf_report(
        db, start, end, drone_id, category, _validate_status(status))
    filename = f"droneops-report-{datetime.utcnow():%Y%m%d-%H%M}.pdf"
    return Response(content=pdf, media_type="application/pdf", headers={
        "Content-Disposition": f'attachment; filename="{filename}"'})
