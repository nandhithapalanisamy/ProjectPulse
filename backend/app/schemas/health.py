from enum import Enum
from typing import List, Optional, Dict
from pydantic import BaseModel

class HealthCategory(str, Enum):
    HEALTHY = "HEALTHY"
    NEEDS_ATTENTION = "NEEDS ATTENTION"
    AT_RISK = "AT RISK"

class ContributionLevel(str, Enum):
    HIGH = "HIGH"
    MODERATE = "MODERATE"
    LOW = "LOW"

class FactorBreakdown(BaseModel):
    name: str
    weight: float
    score: float # 0 - 100
    weighted_score: float # weight * score
    status: str # "GOOD", "NEEDS_IMPROVEMENT", "CRITICAL"
    detail: str

class HealthScoreResponse(BaseModel):
    project_id: str
    score: float # 0 to 100
    category: HealthCategory
    factors: Dict[str, FactorBreakdown]
    reasons_why: List[str]
    recommended_actions: List[str]
    last_calculated_at: str

class StudentEvidence(BaseModel):
    tasks_assigned: int = 0
    tasks_completed: int = 0
    task_completion_rate: float = 0.0
    github_commits: int = 0
    pull_requests: int = 0
    issues_closed: int = 0
    submissions_made: int = 0
    review_attendance: bool = True
    review_score: float = 0.0
    recent_activity_days_ago: Optional[int] = None
    summary_points: List[str] = []

class StudentContribution(BaseModel):
    student_id: str
    student_name: str
    roll_number: Optional[str] = None
    role: str
    indicator: ContributionLevel
    score: float # 0 - 100
    assistive_note: str = "Contribution pattern requires faculty review."
    evidence: StudentEvidence

class ContributionAnalysisResponse(BaseModel):
    project_id: str
    team_size: int
    is_uneven_warning: bool = False
    warning_message: Optional[str] = None
    students: List[StudentContribution]
    disclaimer: str = (
        "AI output is an assistive indicator for faculty review and decision support. "
        "It must never be used to automatically penalize or discipline students."
    )
    analyzed_at: str
