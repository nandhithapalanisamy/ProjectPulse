from enum import Enum
from typing import Optional, List, Dict, Any
from pydantic import BaseModel, Field

class ProjectStatus(str, Enum):
    DRAFT = "Draft"
    TITLE_SUBMITTED = "Title Submitted"
    GUIDE_REVIEW = "Guide Review"
    HOD_VALIDATION = "HOD Validation"
    APPROVED = "Approved"
    IN_PROGRESS = "In Progress"
    NEEDS_ATTENTION = "Needs Attention"
    AT_RISK = "At Risk"
    CHANGES_REQUESTED = "Changes Requested"
    REJECTED = "Rejected"
    COMPLETED = "Completed"
    ARCHIVED = "Archived"
    PENDING_APPROVAL = "Pending Approval" # backward compatibility

class ProjectBase(BaseModel):
    project_id: str
    title: str
    description: str
    domain: str
    sub_domain: Optional[str] = None
    department: str = "Computer Science & Engineering"
    department_code: Optional[str] = "CSE"
    academic_year: str = "2025-2026"
    semester: int = 8
    year: Optional[str] = "IV"
    section: Optional[str] = "A"
    project_type: str = "Final Year Capstone"
    repository_url: Optional[str] = None
    start_date: str
    expected_completion_date: str
    status: ProjectStatus = ProjectStatus.TITLE_SUBMITTED
    guide_id: Optional[str] = None
    guide_name: Optional[str] = None
    coordinator_id: Optional[str] = None
    coordinator_name: Optional[str] = None
    hod_id: Optional[str] = None
    hod_name: Optional[str] = None
    class_advisor_id: Optional[str] = None
    class_advisor_name: Optional[str] = None
    class_advisor_acknowledged: Optional[bool] = False
    class_advisor_acknowledged_at: Optional[str] = None
    # Academic Proposal / Details
    problem_statement: Optional[str] = None
    proposed_solution: Optional[str] = None
    objectives: Optional[List[str]] = []
    technology_stack: Optional[List[str]] = []
    expected_outcome: Optional[str] = None
    current_stage: Optional[str] = "Review 0"
    review_0_approved: Optional[bool] = False
    # Technical & Registration details
    programming_languages: Optional[List[str]] = []
    frameworks: Optional[List[str]] = []
    database_system: Optional[str] = None
    ai_ml_technologies: Optional[List[str]] = []
    tools_platforms: Optional[List[str]] = []
    hardware_details: Optional[str] = None
    # Approvals tracking
    guide_review_status: Optional[str] = None # APPROVED, APPROVED_WITH_CHANGES, RESUBMIT, REJECTED
    guide_rating: Optional[str] = None
    guide_remarks: Optional[str] = None
    guide_reviewed_at: Optional[str] = None
    hod_status: Optional[str] = None # APPROVED, APPROVED_WITH_CHANGES, CHANGES_REQUESTED, REJECTED
    hod_remarks: Optional[str] = None
    hod_approved_at: Optional[str] = None

class ProjectCreate(BaseModel):
    title: str
    description: str
    domain: str
    sub_domain: Optional[str] = None
    department: Optional[str] = "Computer Science & Engineering"
    department_code: Optional[str] = "CSE"
    academic_year: str = "2025-2026"
    semester: int = 8
    year: Optional[str] = "IV"
    section: Optional[str] = "A"
    project_type: str = "Final Year Capstone"
    repository_url: Optional[str] = None
    start_date: str
    expected_completion_date: str
    guide_id: Optional[str] = None
    member_ids: Optional[List[str]] = []
    initial_roles: Optional[dict] = {}
    problem_statement: Optional[str] = None
    proposed_solution: Optional[str] = None
    objectives: Optional[List[str]] = []
    technology_stack: Optional[List[str]] = []
    expected_outcome: Optional[str] = None
    team_name: Optional[str] = None
    # Tech details
    programming_languages: Optional[List[str]] = []
    frameworks: Optional[List[str]] = []
    database_system: Optional[str] = None
    ai_ml_technologies: Optional[List[str]] = []
    tools_platforms: Optional[List[str]] = []
    hardware_details: Optional[str] = None

class ProjectUpdate(BaseModel):
    title: Optional[str] = None
    description: Optional[str] = None
    domain: Optional[str] = None
    sub_domain: Optional[str] = None
    department: Optional[str] = None
    department_code: Optional[str] = None
    academic_year: Optional[str] = None
    semester: Optional[int] = None
    year: Optional[str] = None
    section: Optional[str] = None
    project_type: Optional[str] = None
    repository_url: Optional[str] = None
    start_date: Optional[str] = None
    expected_completion_date: Optional[str] = None
    status: Optional[ProjectStatus] = None
    guide_id: Optional[str] = None
    guide_name: Optional[str] = None
    coordinator_id: Optional[str] = None
    coordinator_name: Optional[str] = None
    hod_id: Optional[str] = None
    hod_name: Optional[str] = None
    class_advisor_id: Optional[str] = None
    class_advisor_name: Optional[str] = None
    class_advisor_acknowledged: Optional[bool] = None
    problem_statement: Optional[str] = None
    proposed_solution: Optional[str] = None
    objectives: Optional[List[str]] = None
    technology_stack: Optional[List[str]] = None
    expected_outcome: Optional[str] = None
    programming_languages: Optional[List[str]] = None
    frameworks: Optional[List[str]] = None
    database_system: Optional[str] = None
    ai_ml_technologies: Optional[List[str]] = None
    tools_platforms: Optional[List[str]] = None
    hardware_details: Optional[str] = None
    guide_change_reason: Optional[str] = None

class GuideChangePayload(BaseModel):
    new_guide_id: str
    reason: str = Field(..., min_length=3)

class ProjectResponse(ProjectBase):
    id: str
    created_at: str
    updated_at: Optional[str] = None
    team_id: Optional[str] = None
    team_name: Optional[str] = None
    team_members: Optional[List[Dict[str, Any]]] = []
    team_members_count: int = 0
    health_score: Optional[float] = None
    health_category: Optional[str] = None
    health_factors: Optional[Dict[str, Any]] = None
    completion_percentage: float = 0.0

class RegistrationSheetResponse(BaseModel):
    project: ProjectResponse
    team: Optional[Dict[str, Any]] = None
    department_details: Optional[Dict[str, Any]] = None
    review_0_details: Optional[Dict[str, Any]] = None
    generated_at: str

