from enum import Enum
from typing import Optional
from pydantic import BaseModel

class TaskStatus(str, Enum):
    TODO = "TODO"
    IN_PROGRESS = "IN_PROGRESS"
    COMPLETED = "COMPLETED"
    OVERDUE = "OVERDUE"

class TaskPriority(str, Enum):
    LOW = "LOW"
    MEDIUM = "MEDIUM"
    HIGH = "HIGH"
    CRITICAL = "CRITICAL"

class TaskBase(BaseModel):
    project_id: str
    milestone_id: Optional[str] = None
    title: str
    description: str
    assigned_student_id: Optional[str] = None
    assigned_student_name: Optional[str] = None
    priority: TaskPriority = TaskPriority.MEDIUM
    due_date: str
    status: TaskStatus = TaskStatus.TODO
    completion_date: Optional[str] = None

class TaskCreate(BaseModel):
    project_id: str
    milestone_id: Optional[str] = None
    title: str
    description: str
    assigned_student_id: Optional[str] = None
    priority: Optional[TaskPriority] = TaskPriority.MEDIUM
    due_date: str

class TaskUpdate(BaseModel):
    title: Optional[str] = None
    description: Optional[str] = None
    milestone_id: Optional[str] = None
    assigned_student_id: Optional[str] = None
    priority: Optional[TaskPriority] = None
    due_date: Optional[str] = None
    status: Optional[TaskStatus] = None
    completion_date: Optional[str] = None

class TaskResponse(TaskBase):
    id: str
    created_at: str
    updated_at: Optional[str] = None
    milestone_title: Optional[str] = None
