from typing import Optional, List
from pydantic import BaseModel, Field

class DepartmentBase(BaseModel):
    name: str
    code: str
    hod_id: Optional[str] = None
    hod_name: Optional[str] = None
    coordinator_ids: List[str] = []
    class_advisor_ids: List[str] = []
    academic_year: str = "2025-2026"
    is_active: bool = True

class DepartmentCreate(DepartmentBase):
    pass

class DepartmentUpdate(BaseModel):
    name: Optional[str] = None
    code: Optional[str] = None
    hod_id: Optional[str] = None
    hod_name: Optional[str] = None
    coordinator_ids: Optional[List[str]] = None
    class_advisor_ids: Optional[List[str]] = None
    academic_year: Optional[str] = None
    is_active: Optional[bool] = None

class DepartmentResponse(DepartmentBase):
    id: str
    department_id: str
    total_projects: int = 0
    total_students: int = 0
    total_faculty: int = 0
    created_at: Optional[str] = None
    updated_at: Optional[str] = None
