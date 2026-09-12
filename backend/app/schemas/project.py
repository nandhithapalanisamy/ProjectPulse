from enum import Enum
from typing import Optional, List
from pydantic import BaseModel, Field
from datetime import datetime

class ProjectStatus(str, Enum):
    DRAFT = "Draft"
    PENDING_APPROVAL = "Pending Approval"
    APPROVED = "Approved"
    IN_PROGRESS = "In Progress"
    NEEDS_ATTENTION = "Needs Attention"
    AT_RISK = "At Risk"
    COMPLETED = "Completed"
    ARCHIVED = "Archived"

class ProjectBase(BaseModel):
    project_id: str
    title: str
    description: str
    domain: str
    academic_year: str = "2025-2026"
    semester: int = 8
    project_type: str = "Final Year Capstone"
    repository_url: Optional[str] = None
    start_date: str
    expected_completion_date: str
    status: ProjectStatus = ProjectStatus.PENDING_APPROVAL
    guide_id: Optional[str] = None
    guide_name: Optional[str] = None
    coordinator_id: Optional[str] = None
    coordinator_name: Optional[str] = None

class ProjectCreate(BaseModel):
    title: str
    description: str
    domain: str
    academic_year: str = "2025-2026"
    semester: int = 8
    project_type: str = "Final Year Capstone"
    repository_url: Optional[str] = None
    start_date: str
    expected_completion_date: str
    guide_id: Optional[str] = None
    member_ids: Optional[List[str]] = []
    initial_roles: Optional[dict] = {}

class ProjectUpdate(BaseModel):
    title: Optional[str] = None
    description: Optional[str] = None
    domain: Optional[str] = None
    academic_year: Optional[str] = None
    semester: Optional[int] = None
    project_type: Optional[str] = None
    repository_url: Optional[str] = None
    start_date: Optional[str] = None
    expected_completion_date: Optional[str] = None
    status: Optional[ProjectStatus] = None
    guide_id: Optional[str] = None
    coordinator_id: Optional[str] = None

class ProjectResponse(ProjectBase):
    id: str
    created_at: str
    updated_at: Optional[str] = None
    team_id: Optional[str] = None
    team_members_count: int = 0
    health_score: Optional[float] = None
    health_category: Optional[str] = None
    completion_percentage: float = 0.0
