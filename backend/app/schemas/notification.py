from enum import Enum
from typing import Optional
from pydantic import BaseModel

class NotificationType(str, Enum):
    PROJECT_SUBMISSION = "Project Submission"
    PROJECT_APPROVAL = "Project Approval"
    PROJECT_REJECTION = "Project Rejection"
    CHANGES_REQUESTED = "Changes Requested"
    GUIDE_ASSIGNMENT = "Guide Assignment"
    REVIEW_SCHEDULED = "Review Scheduled"
    REVIEW_DATE_CHANGED = "Review Date Changed"
    REVIEW_SUBMITTED = "Review Submitted"
    REVIEW_COMPLETED = "Review Completed"
    TASK_ASSIGNED = "Task Assigned"
    TASK_COMPLETED = "Task Completed"
    TASK_OVERDUE = "Task Overdue"
    PROJECT_OVERDUE = "Project Overdue"
    UPCOMING_DEADLINE = "Upcoming Deadline"
    OVERDUE_MILESTONE = "Overdue Milestone"
    NEW_TASK = "New Task Assigned"
    SUBMISSION_RECEIVED = "Submission Received"
    SUBMISSION_REVIEWED = "Submission Reviewed"
    HEALTH_CHANGED = "Project Health Changed"
    PROJECT_AT_RISK = "Project Became At Risk"
    FEEDBACK_RECEIVED = "Guide Feedback Received"
    GENERAL = "General Notice"

class NotificationBase(BaseModel):
    recipient_id: str
    title: str
    message: str
    notification_type: str = "General Notice"
    project_id: Optional[str] = None
    link: Optional[str] = None
    is_read: bool = False

class NotificationCreate(NotificationBase):
    pass

class NotificationResponse(NotificationBase):
    id: str
    created_at: str
