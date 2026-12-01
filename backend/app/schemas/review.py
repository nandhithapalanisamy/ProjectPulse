from enum import Enum
from typing import List, Optional, Dict, Any
from pydantic import BaseModel, Field, model_validator

class ReviewType(str, Enum):
    REVIEW_0 = "Review 0"
    REVIEW_1 = "Review 1"
    REVIEW_2 = "Review 2"
    REVIEW_3 = "Review 3"
    REVIEW_4 = "Review 4"
    REVIEW_5 = "Review 5"
    REVIEW_6 = "Review 6"

class ReviewStatus(str, Enum):
    NOT_STARTED = "Not Started"
    SCHEDULED = "Scheduled"
    SUBMISSION_PENDING = "Submission Pending"
    SUBMITTED = "Submitted"
    UNDER_REVIEW = "Under Review"
    CHANGES_REQUESTED = "Changes Requested"
    APPROVED = "Approved"
    REJECTED = "Rejected"
    COMPLETED = "Completed"
    OVERDUE = "Overdue"

class ScoringCriterion(BaseModel):
    name: str # e.g. "Technical Progress", "Documentation", "Implementation", "Testing", "Student Contribution"
    max_marks: float = 20.0
    awarded_marks: float = 0.0

class IndividualCriterionEvaluation(BaseModel):
    name: str
    max_marks: float = Field(..., gt=0)
    awarded_marks: float = Field(..., ge=0)

    @model_validator(mode="after")
    def marks_within_limit(self):
        if self.awarded_marks > self.max_marks:
            raise ValueError(f"Awarded marks for {self.name} cannot exceed {self.max_marks}")
        return self

class IndividualEvaluation(BaseModel):
    student_id: str
    student_name: str
    criteria: List[IndividualCriterionEvaluation]
    feedback: Optional[str] = None
    strengths: List[str] = []
    improvement_areas: List[str] = []
    evaluator: Optional[str] = None
    evaluated_at: Optional[str] = None
    total_score: Optional[float] = None
    cutoff: float = Field(default=50.0, ge=0, le=100)
    passed: Optional[bool] = None

    @model_validator(mode="after")
    def derive_total(self):
        total = round(sum(c.awarded_marks for c in self.criteria), 2)
        maximum = round(sum(c.max_marks for c in self.criteria), 2)
        if maximum != 100:
            raise ValueError("Review criteria must total exactly 100 marks")
        self.total_score = total
        self.passed = total >= self.cutoff
        return self

class StudentEvaluation(BaseModel):
    student_id: str
    student_name: str
    attendance: bool = True
    marks: float = 0.0 # out of 100
    individual_feedback: Optional[str] = None
    contribution_rating: Optional[str] = "GOOD" # EXCELLENT, GOOD, SATISFACTORY, NEEDS_IMPROVEMENT, UNSATISFACTORY

class ReviewSubmissionDetails(BaseModel):
    # For Review 0 (Project Title / Initial Proposal)
    project_title: Optional[str] = None
    problem_statement: Optional[str] = None
    proposed_solution: Optional[str] = None
    domain: Optional[str] = None
    objectives: Optional[List[str]] = []
    team_members: Optional[List[str]] = []
    guide_name: Optional[str] = None
    expected_outcome: Optional[str] = None
    initial_technology_stack: Optional[List[str]] = []
    initial_submission_date: Optional[str] = None
    # For Review 1 (Literature Survey & Planning)
    literature_survey: Optional[str] = None
    existing_system: Optional[str] = None
    existing_research: Optional[str] = None
    research_gap: Optional[str] = None
    proposed_system: Optional[str] = None
    methodology: Optional[str] = None
    references: Optional[List[str]] = []
    project_plan: Optional[str] = None
    # For Review 2 (System Analysis & Architecture)
    requirements: Optional[str] = None
    functional_requirements: Optional[List[str]] = []
    non_functional_requirements: Optional[List[str]] = []
    system_architecture: Optional[str] = None
    module_design: Optional[str] = None
    database_design: Optional[str] = None
    uml_diagrams: Optional[List[str]] = []
    prototype_progress: Optional[str] = None
    # For Review 3 (Implementation)
    modules_completed: Optional[List[str]] = []
    coding_progress: Optional[str] = None
    backend_details: Optional[str] = None
    frontend_details: Optional[str] = None
    api_integration: Optional[str] = None
    github_activity_summary: Optional[str] = None
    # For Review 4 (Testing & Results)
    test_cases: Optional[List[str]] = []
    testing_methodology: Optional[str] = None
    bugs_identified: Optional[int] = 0
    bugs_fixed: Optional[int] = 0
    test_results: Optional[str] = None
    performance_metrics: Optional[str] = None
    # For Review 5 (Final Implementation & Documentation)
    complete_implementation_summary: Optional[str] = None
    documentation_url: Optional[str] = None
    project_report_status: Optional[str] = None
    # For Review 6 (Final Review / Viva)
    viva_summary: Optional[str] = None
    objectives_achieved_summary: Optional[str] = None
    # Attachments & notes
    document_url: Optional[str] = None
    file_name: Optional[str] = None
    notes: Optional[str] = None
    submitted_at: Optional[str] = None
    submitted_by: Optional[str] = None

class ReviewBase(BaseModel):
    project_id: str
    review_stage: int = 0 # 0 for Review 0, 1 for Review 1, etc.
    review_type: ReviewType
    title: str
    scheduled_date: str # ISO date string
    scheduled_time: Optional[str] = "10:00 AM"
    venue: str = "Seminar Hall 2 / Online Panel"
    panel_members: List[str] = []
    evaluation_criteria: List[str] = [
        "Technical Progress",
        "Documentation",
        "Implementation",
        "Testing",
        "Student Contribution"
    ]
    scoring_breakdown: List[ScoringCriterion] = [
        ScoringCriterion(name="Technical Progress", max_marks=20.0, awarded_marks=0.0),
        ScoringCriterion(name="Documentation", max_marks=20.0, awarded_marks=0.0),
        ScoringCriterion(name="Implementation", max_marks=20.0, awarded_marks=0.0),
        ScoringCriterion(name="Testing", max_marks=20.0, awarded_marks=0.0),
        ScoringCriterion(name="Student Contribution", max_marks=20.0, awarded_marks=0.0),
    ]
    status: ReviewStatus = ReviewStatus.NOT_STARTED
    max_marks: float = 100.0
    overall_marks: Optional[float] = None
    rating: Optional[str] = None # EXCELLENT, GOOD, SATISFACTORY, NEEDS_IMPROVEMENT, UNSATISFACTORY
    decision: Optional[str] = None # APPROVED, APPROVED_WITH_CHANGES, RESUBMIT, REJECTED
    progress_percentage: Optional[float] = 0.0
    checklist: List[str] = [] # Required items checklist
    checklist_completed: List[str] = [] # Checked off items
    completed_items: List[str] = []
    needs_improvement: List[str] = []
    strengths: List[str] = []
    weaknesses: List[str] = []
    required_improvements: List[str] = []
    reviewer_comments: Optional[str] = None
    next_action: Optional[str] = None
    next_review_date: Optional[str] = None
    overall_feedback: Optional[str] = None
    student_evaluations: List[StudentEvaluation] = []
    individual_evaluations: List[IndividualEvaluation] = []
    cutoff: float = 50.0
    completed_at: Optional[str] = None
    edit_deadline: Optional[str] = None
    guide_hod_remarks: Optional[str] = None
    previous_review: Optional[Dict[str, Any]] = None
    submission_details: Optional[ReviewSubmissionDetails] = None
    # Guide evaluation details for Review 0 & reviews
    guide_decision: Optional[str] = None # APPROVED, APPROVED_WITH_CHANGES, RESUBMIT, REJECTED
    guide_rating: Optional[str] = None
    guide_comments: Optional[str] = None
    guide_evaluated_at: Optional[str] = None
    guide_evaluated_by: Optional[str] = None
    # HOD Validation details
    hod_validation_status: Optional[str] = None # PENDING, APPROVED, APPROVED_WITH_CHANGES, CHANGES_REQUESTED, REJECTED
    hod_comments: Optional[str] = None
    hod_validated_at: Optional[str] = None
    hod_validated_by: Optional[str] = None
    # Coordinator stage approval (backward compatibility)
    coordinator_approval_status: Optional[str] = None # PENDING, APPROVED, CHANGES_REQUESTED, REJECTED
    coordinator_comments: Optional[str] = None
    coordinator_decided_at: Optional[str] = None
    coordinator_name: Optional[str] = None
    evaluated_by: Optional[str] = None
    evaluated_at: Optional[str] = None
    # Rescheduling tracking
    rescheduling_history: List[Dict[str, Any]] = []
    is_locked: bool = False
    lock_reason: Optional[str] = None
    notes: Optional[str] = None

class ReschedulingRecord(BaseModel):
    previous_date: str
    previous_time: Optional[str] = None
    new_date: str
    new_time: Optional[str] = None
    changed_by: str
    changed_by_name: Optional[str] = None
    changed_at: str
    reason: str

class ReviewCreate(BaseModel):
    project_id: str
    review_stage: int = 0
    review_type: ReviewType
    title: str
    scheduled_date: str
    scheduled_time: Optional[str] = "10:00 AM"
    venue: Optional[str] = "Seminar Hall 2"
    panel_members: Optional[List[str]] = []
    evaluation_criteria: Optional[List[str]] = None
    checklist: Optional[List[str]] = []
    max_marks: Optional[float] = 100.0
    notes: Optional[str] = None

class ReviewUpdate(BaseModel):
    title: Optional[str] = None
    scheduled_date: Optional[str] = None
    scheduled_time: Optional[str] = None
    venue: Optional[str] = None
    panel_members: Optional[List[str]] = None
    checklist_completed: Optional[List[str]] = None
    notes: Optional[str] = None
    status: Optional[ReviewStatus] = None
    reschedule_reason: Optional[str] = None

class ReviewEvaluate(BaseModel):
    overall_marks: Optional[float] = None
    scoring_breakdown: Optional[List[ScoringCriterion]] = None
    rating: Optional[str] = None # Automatically computed or overridden
    decision: Optional[str] = "APPROVED" # APPROVED, APPROVED_WITH_CHANGES, RESUBMIT, REJECTED
    progress_percentage: Optional[float] = None
    completed_items: Optional[List[str]] = []
    needs_improvement: Optional[List[str]] = []
    strengths: Optional[List[str]] = []
    weaknesses: Optional[List[str]] = []
    required_improvements: Optional[List[str]] = []
    reviewer_comments: str
    next_action: Optional[str] = None
    next_review_date: Optional[str] = None
    student_evaluations: Optional[List[StudentEvaluation]] = []
    individual_evaluations: List[IndividualEvaluation] = []
    cutoff: Optional[float] = Field(default=None, ge=0, le=100)
    guide_hod_remarks: Optional[str] = None
    checklist_completed: Optional[List[str]] = None
    status: ReviewStatus = ReviewStatus.COMPLETED

class Review0GuideEvaluation(BaseModel):
    overall_score: float = Field(..., ge=0, le=100)
    rating: str # EXCELLENT, GOOD, SATISFACTORY, NEEDS_IMPROVEMENT, UNSATISFACTORY
    decision: str # APPROVED, APPROVED_WITH_CHANGES, RESUBMIT, REJECTED
    strengths: List[str] = []
    weaknesses: List[str] = []
    improvement_areas: List[str] = []
    required_changes: List[str] = []
    recommendation: Optional[str] = None
    comments: str
    individual_evaluations: Optional[List[IndividualEvaluation]] = []
    cutoff: float = Field(default=50.0, ge=0, le=100)

class CutoffUpdatePayload(BaseModel):
    cutoff: float = Field(..., ge=0, le=100)

class HODValidationPayload(BaseModel):
    decision: str # "APPROVE", "APPROVE_WITH_CHANGES", "REQUEST_CHANGES", "REJECT"
    comments: str
    remarks: Optional[str] = None

class ReviewSubmitPayload(BaseModel):
    submission_details: ReviewSubmissionDetails
    status: Optional[ReviewStatus] = ReviewStatus.SUBMITTED

class CoordinatorApprovalPayload(BaseModel):
    decision: str # "APPROVE", "CHANGES_REQUESTED", "REJECT"
    comments: str
    next_review_date: Optional[str] = None

class ReviewResponse(ReviewBase):
    id: str
    created_at: str
    updated_at: Optional[str] = None
    project_title: Optional[str] = None
    project_code: Optional[str] = None

