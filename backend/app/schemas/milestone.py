from enum import Enum
from typing import Optional, List
from pydantic import BaseModel, Field

class MilestoneStatus(str, Enum):
    NOT_STARTED = "Not Started"
    IN_PROGRESS = "In Progress"
    SUBMITTED = "Submitted"
    UNDER_REVIEW = "Under Review"
    APPROVED = "Approved"
    DELAYED = "Delayed"
    COMPLETED = "Completed"

class MilestoneBase(BaseModel):
    project_id: str
    title: str
    description: str
    start_date: str
    due_date: str
    order_index: int = 1
    completion_percentage: float = 0.0
    status: MilestoneStatus = MilestoneStatus.NOT_STARTED
    submission_requirement: str = "Technical report and source code archive"
    submission_status: str = "Pending" # Pending, Submitted, Approved, Rejected
    faculty_feedback: Optional[str] = None
    faculty_score: Optional[float] = None # e.g. marks out of 100

class MilestoneCreate(BaseModel):
    project_id: str
    title: str
    description: str
    start_date: str
    due_date: str
    order_index: Optional[int] = 1
    submission_requirement: Optional[str] = "Milestone document & code submission"

class MilestoneUpdate(BaseModel):
    title: Optional[str] = None
    description: Optional[str] = None
    start_date: Optional[str] = None
    due_date: Optional[str] = None
    order_index: Optional[int] = None
    completion_percentage: Optional[float] = None
    status: Optional[MilestoneStatus] = None
    submission_requirement: Optional[str] = None
    submission_status: Optional[str] = None
    faculty_feedback: Optional[str] = None
    faculty_score: Optional[float] = None

class MilestoneResponse(MilestoneBase):
    id: str
    created_at: str
    updated_at: Optional[str] = None
    task_count: int = 0
    completed_task_count: int = 0
