from enum import Enum
from typing import List, Optional, Dict
from pydantic import BaseModel

class ReviewType(str, Enum):
    REVIEW_1 = "Review 1"
    REVIEW_2 = "Review 2"
    REVIEW_3 = "Review 3"
    FINAL_REVIEW = "Final Review"

class ReviewStatus(str, Enum):
    SCHEDULED = "Scheduled"
    COMPLETED = "Completed"
    CANCELLED = "Cancelled"
    POSTPONED = "Postponed"

class StudentEvaluation(BaseModel):
    student_id: str
    student_name: str
    attendance: bool = True
    marks: float = 0.0 # e.g. out of 50 or 100
    individual_feedback: Optional[str] = None
    contribution_rating: Optional[str] = "GOOD" # EXCELLENT, GOOD, AVERAGE, POOR

class ReviewBase(BaseModel):
    project_id: str
    review_type: ReviewType
    title: str
    scheduled_date: str # ISO date string
    venue: str = "Seminar Hall 2 / Online Panel"
    panel_members: List[str] = [] # Names or user IDs of evaluators
    evaluation_criteria: List[str] = [
        "Problem Definition & Novelty",
        "System Architecture & Methodology",
        "Implementation Quality & Demo",
        "Team Presentation & Q&A"
    ]
    status: ReviewStatus = ReviewStatus.SCHEDULED
    max_marks: float = 100.0
    overall_marks: Optional[float] = None
    overall_feedback: Optional[str] = None
    student_evaluations: List[StudentEvaluation] = []

class ReviewCreate(BaseModel):
    project_id: str
    review_type: ReviewType
    title: str
    scheduled_date: str
    venue: Optional[str] = "Seminar Hall 2"
    panel_members: Optional[List[str]] = []
    evaluation_criteria: Optional[List[str]] = None
    max_marks: Optional[float] = 100.0

class ReviewEvaluate(BaseModel):
    overall_marks: float
    overall_feedback: str
    student_evaluations: List[StudentEvaluation]
    status: ReviewStatus = ReviewStatus.COMPLETED

class ReviewResponse(ReviewBase):
    id: str
    created_at: str
    project_title: Optional[str] = None
    project_code: Optional[str] = None
