from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field

Source = Literal["manual", "automated"]
Priority = Literal["low", "normal", "high", "critical"]
RunStatus = Literal["passed", "failed", "blocked"]
Severity = Literal["critical", "major", "minor", "trivial"]
DefectStatus = Literal["open", "fixed", "closed", "reopened"]

class TestCaseCreate(BaseModel):
    code: str = Field(min_length=2, max_length=30)
    title: str = Field(min_length=3, max_length=240)
    module: str = Field(default="", max_length=80)
    requirement_ref: str = Field(default="", max_length=60)
    preconditions: str = Field(default="", max_length=4000)
    steps: str = Field(default="", max_length=8000)
    expected_result: str = Field(default="", max_length=4000)
    priority: Priority = "normal"
    source: Source = "manual"

class TestCaseUpdate(BaseModel):
    title: str | None = Field(default=None, min_length=3, max_length=240)
    module: str | None = Field(default=None, max_length=80)
    requirement_ref: str | None = Field(default=None, max_length=60)
    preconditions: str | None = Field(default=None, max_length=4000)
    steps: str | None = Field(default=None, max_length=8000)
    expected_result: str | None = Field(default=None, max_length=4000)
    priority: Priority | None = None
    source: Source | None = None

class TestCaseOut(BaseModel):
    id: int
    code: str
    title: str
    module: str
    requirement_ref: str
    preconditions: str
    steps: str
    expected_result: str
    actual_result: str
    status: str
    source: str
    priority: str
    created_at: datetime
    run_count: int = 0

    class Config:
        from_attributes = True

class TestRunCreate(BaseModel):
    status: RunStatus
    actual_result: str = Field(default="", max_length=4000)
    source: Source | None = None

class TestRunOut(BaseModel):
    id: int
    test_case_id: int | None
    test_case_code: str = ""
    name: str
    source: str
    status: str
    actual_result: str
    executed_by: str
    executed_at: datetime

    class Config:
        from_attributes = True

class DefectCreate(BaseModel):
    code: str = Field(min_length=2, max_length=30)
    title: str = Field(min_length=3, max_length=240)
    description: str = Field(default="", max_length=8000)
    severity: Severity = "major"
    status: DefectStatus = "open"
    found_in: str = Field(default="", max_length=160)
    root_cause: str = Field(default="", max_length=4000)
    fix: str = Field(default="", max_length=4000)
    test_case_id: int | None = None

class DefectUpdate(BaseModel):
    title: str | None = Field(default=None, min_length=3, max_length=240)
    description: str | None = Field(default=None, max_length=8000)
    severity: Severity | None = None
    status: DefectStatus | None = None
    found_in: str | None = Field(default=None, max_length=160)
    root_cause: str | None = Field(default=None, max_length=4000)
    fix: str | None = Field(default=None, max_length=4000)
    test_case_id: int | None = None

class DefectOut(BaseModel):
    id: int
    code: str
    title: str
    description: str
    severity: str
    status: str
    found_in: str
    root_cause: str
    fix: str
    test_case_id: int | None
    created_at: datetime
    resolved_at: datetime | None

    class Config:
        from_attributes = True
