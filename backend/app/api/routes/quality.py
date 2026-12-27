"""Quality routes."""
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, require_roles
from app.db.session import get_db
from app.models.core import Role, User
from app.schemas.quality import (
    DefectCreate, DefectOut, DefectUpdate, TestCaseCreate, TestCaseOut,
    TestCaseUpdate, TestRunCreate, TestRunOut,
)
from app.services import access_service, quality_service
from app.services.quality_service import QualityError

router = APIRouter(tags=["quality"])
writers = require_roles(Role.ADMIN, Role.PLANNER)

def _handle(fn):
    try:
        return fn()
    except QualityError as exc:
        code = (status.HTTP_404_NOT_FOUND if "not found" in str(exc)
                else status.HTTP_409_CONFLICT)
        raise HTTPException(code, str(exc))

@router.get("/quality/metrics")
def metrics(db: Session = Depends(get_db), _: User = Depends(get_current_user)):
    return quality_service.metrics(db)

@router.get("/quality/test-cases", response_model=list[TestCaseOut])
def list_test_cases(source: str | None = Query(None),
                    module: str | None = Query(None),
                    db: Session = Depends(get_db),
                    _: User = Depends(get_current_user)):
    if source and source not in ("manual", "automated"):
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_ENTITY,
                            f"Unknown source: {source}")
    return quality_service.list_test_cases(db, source, module)

@router.post("/quality/test-cases", response_model=TestCaseOut,
             status_code=status.HTTP_201_CREATED)
def create_test_case(data: TestCaseCreate, db: Session = Depends(get_db),
                     actor: User = Depends(writers)):
    return _handle(lambda: quality_service.create_test_case(db, data, actor))

@router.patch("/quality/test-cases/{case_id}", response_model=TestCaseOut)
def update_test_case(case_id: int, data: TestCaseUpdate,
                     db: Session = Depends(get_db),
                     actor: User = Depends(writers)):
    return _handle(lambda: quality_service.update_test_case(db, case_id, data, actor))

@router.delete("/quality/test-cases/{case_id}")
def delete_test_case(case_id: int, db: Session = Depends(get_db),
                     actor: User = Depends(get_current_user)):
    try:
        grant = access_service.require_delete(db, actor, "test_case", case_id)
    except access_service.AccessError as exc:
        raise HTTPException(status.HTTP_403_FORBIDDEN, str(exc))
    result = _handle(lambda: quality_service.delete_test_case(db, case_id, actor)
                     or {"deleted": case_id})
    access_service.consume_grant(db, actor, grant)
    return result

@router.post("/quality/test-cases/{case_id}/runs", response_model=TestRunOut,
             status_code=status.HTTP_201_CREATED)
def record_run(case_id: int, data: TestRunCreate,
               db: Session = Depends(get_db),
               actor: User = Depends(get_current_user)):
    return _handle(lambda: quality_service.record_run(db, case_id, data, actor))

@router.get("/quality/test-runs", response_model=list[TestRunOut])
def list_runs(source: str | None = Query(None),
              test_case_id: int | None = Query(None),
              db: Session = Depends(get_db),
              _: User = Depends(get_current_user)):
    if source and source not in ("manual", "automated"):
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_ENTITY,
                            f"Unknown source: {source}")
    return quality_service.list_runs(db, source, test_case_id)

@router.get("/quality/defects", response_model=list[DefectOut])
def list_defects(status_filter: str | None = Query(None, alias="status"),
                 severity: str | None = Query(None),
                 db: Session = Depends(get_db),
                 _: User = Depends(get_current_user)):
    return quality_service.list_defects(db, status_filter, severity)

@router.post("/quality/defects", response_model=DefectOut,
             status_code=status.HTTP_201_CREATED)
def create_defect(data: DefectCreate, db: Session = Depends(get_db),
                  actor: User = Depends(writers)):
    return _handle(lambda: quality_service.create_defect(db, data, actor))

@router.patch("/quality/defects/{defect_id}", response_model=DefectOut)
def update_defect(defect_id: int, data: DefectUpdate,
                  db: Session = Depends(get_db),
                  actor: User = Depends(writers)):
    return _handle(lambda: quality_service.update_defect(db, defect_id, data, actor))

@router.delete("/quality/defects/{defect_id}")
def delete_defect(defect_id: int, db: Session = Depends(get_db),
                  actor: User = Depends(get_current_user)):
    try:
        grant = access_service.require_delete(db, actor, "defect", defect_id)
    except access_service.AccessError as exc:
        raise HTTPException(status.HTTP_403_FORBIDDEN, str(exc))
    result = _handle(lambda: quality_service.delete_defect(db, defect_id, actor)
                     or {"deleted": defect_id})
    access_service.consume_grant(db, actor, grant)
    return result
