from enum import Enum
from typing import Optional
from pydantic import BaseModel

class NotificationType(str, Enum):
    UPCOMING_DEADLINE = "Upcoming Deadline"
    OVERDUE_MILESTONE = "Overdue Milestone"
    NEW_TASK = "New Task Assigned"
    SUBMISSION_RECEIVED = "Submission Received"
    SUBMISSION_REVIEWED = "Submission Reviewed"
    REVIEW_SCHEDULED = "Review Scheduled"
    HEALTH_CHANGED = "Project Health Changed"
    PROJECT_AT_RISK = "Project Became At Risk"
    FEEDBACK_RECEIVED = "Guide Feedback Received"
    GENERAL = "General Notice"

class NotificationBase(BaseModel):
    recipient_id: str
    title: str
    message: str
    notification_type: NotificationType
    project_id: Optional[str] = None
    link: Optional[str] = None
    is_read: bool = False

class NotificationCreate(NotificationBase):
    pass

class NotificationResponse(NotificationBase):
    id: str
    created_at: str
