from enum import Enum
from typing import Optional
from pydantic import BaseModel

class SubmissionStatus(str, Enum):
    SUBMITTED = "Submitted"
    UNDER_REVIEW = "Under Review"
    APPROVED = "Approved"
    REJECTED = "Rejected"

class SubmissionBase(BaseModel):
    project_id: str
    milestone_id: str
    version: int = 1
    title: str
    notes: Optional[str] = None
    file_name: str
    file_size_bytes: int
    file_type: str
    file_url: str
    submitted_by: str # student user id
    submitted_by_name: str
    submission_date: str
    is_late: bool = False
    late_by_days: int = 0
    timeliness_label: str = "ON TIME" # "ON TIME" or "LATE BY X DAYS"
    status: SubmissionStatus = SubmissionStatus.SUBMITTED
    faculty_feedback: Optional[str] = None
    faculty_reviewed_by: Optional[str] = None
    faculty_reviewed_at: Optional[str] = None
    marks_awarded: Optional[float] = None

class SubmissionCreate(BaseModel):
    project_id: str
    milestone_id: str
    title: str
    notes: Optional[str] = None

class SubmissionReview(BaseModel):
    status: SubmissionStatus
    faculty_feedback: str
    marks_awarded: Optional[float] = None

class SubmissionResponse(SubmissionBase):
    id: str
    created_at: str
    milestone_title: Optional[str] = None
