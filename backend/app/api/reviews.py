import io
import uuid
from datetime import datetime, timezone, timedelta
from typing import List, Optional, Dict, Any
from fastapi import APIRouter, Depends, HTTPException, status, Query
from fastapi.responses import StreamingResponse
from reportlab.lib.pagesizes import letter
from reportlab.lib import colors
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.enums import TA_CENTER, TA_LEFT, TA_RIGHT
from pydantic import BaseModel, Field
from app.db.mongodb import get_collection
from app.auth.dependencies import get_current_user, require_faculty, require_coordinator, require_hod
from app.schemas.user import UserResponse, UserRole
from app.schemas.review import (
    ReviewResponse, 
    ReviewCreate, 
    ReviewUpdate, 
    ReviewEvaluate, 
    Review0GuideEvaluation,
    HODValidationPayload,
    ReviewStatus, 
    ReviewType,
    ReviewSubmitPayload,
    CoordinatorApprovalPayload,
    ScoringCriterion,
    StudentEvaluation,
    CutoffUpdatePayload
)
from app.utils.activity import log_project_activity, send_notification, notify_team_members, notify_guide_and_coordinator

router = APIRouter(prefix="/reviews", tags=["Reviews"])

REVIEW_RUBRICS = {
    0: [("Idea & Problem Understanding", 15), ("Innovation/Novelty", 15), ("Communication", 15), ("PPT Quality & Presentation", 15), ("Solution & Feasibility", 20), ("Teamwork & Individual Effort", 20)],
    1: [("Literature Survey", 15), ("Research Gap", 15), ("Methodology & Planning", 15), ("Progress from Review 0", 20), ("Communication & Presentation", 15), ("Teamwork & Individual Effort", 20)],
    2: [("Requirements Analysis", 15), ("System Architecture", 15), ("Database/Data Design", 15), ("Module/UI Design", 15), ("Prototype/Development Progress", 20), ("Communication & Teamwork", 20)],
    3: [("Module Implementation", 20), ("Code Quality", 15), ("Frontend/UI", 15), ("Backend/API/Database Integration", 15), ("GitHub/Development Activity", 10), ("Communication", 10), ("Teamwork & Individual Effort", 15)],
    4: [("Test Case Design", 15), ("Testing & Validation", 15), ("Bug Identification & Fixing", 15), ("Results/Accuracy/Performance", 20), ("Results Documentation", 10), ("Communication", 10), ("Teamwork & Individual Effort", 15)],
    5: [("Complete Implementation", 20), ("System Integration", 15), ("Project Documentation", 15), ("Results & Demonstration", 15), ("UI/Usability/Quality", 10), ("Communication", 10), ("Teamwork & Individual Contribution", 15)],
    6: [("Final Demonstration", 20), ("Technical Knowledge & Viva", 20), ("Individual Contribution", 15), ("Communication & Presentation", 15), ("Innovation/Problem Solving", 10), ("Report & Documentation", 10), ("Teamwork & Professionalism", 10)],
}

def rubric_for_stage(stage: int) -> List[Dict[str, float]]:
    return [{"name": name, "max_marks": float(max_marks), "awarded_marks": 0.0} for name, max_marks in REVIEW_RUBRICS[stage]]

def create_individual_evaluations(
    stage: int,
    active_students: Dict[str, dict],
    eval_in_individual: Optional[List[Any]],
    legacy_student_evals: Optional[List[Any]],
    overall_marks: Optional[float],
    cutoff: float,
    evaluator_name: str,
    evaluated_at: str
) -> List[Dict[str, Any]]:
    individual_data = []
    stage_rubric = rubric_for_stage(stage)
    rubric_dict = {c["name"]: c["max_marks"] for c in stage_rubric}

    if eval_in_individual and len(eval_in_individual) > 0:
        for item in eval_in_individual:
            data = item.model_dump() if hasattr(item, "model_dump") else dict(item)
            s_id = data.get("student_id")
            if s_id not in active_students:
                continue
            data["student_name"] = active_students[s_id].get("student_name", data.get("student_name", "Student"))
            data["evaluator"] = evaluator_name
            data["evaluated_at"] = evaluated_at
            data["cutoff"] = cutoff
            
            criteria = []
            for c in data.get("criteria", []):
                c_data = c.model_dump() if hasattr(c, "model_dump") else dict(c)
                name = c_data.get("name")
                max_m = rubric_dict.get(name, c_data.get("max_marks", 20.0))
                awarded = max(0.0, min(float(c_data.get("awarded_marks", 0.0)), max_m))
                criteria.append({"name": name, "max_marks": max_m, "awarded_marks": awarded})
            
            if not criteria:
                criteria = rubric_for_stage(stage)
                
            total = round(sum(c["awarded_marks"] for c in criteria), 2)
            data["criteria"] = criteria
            data["total_score"] = total
            data["passed"] = total >= cutoff
            individual_data.append(data)
            
        evaluated_ids = {ev["student_id"] for ev in individual_data}
        for s_id, s_info in active_students.items():
            if s_id not in evaluated_ids:
                criteria = rubric_for_stage(stage)
                individual_data.append({
                    "student_id": s_id,
                    "student_name": s_info.get("student_name", "Student"),
                    "criteria": criteria,
                    "feedback": "Evaluation pending",
                    "strengths": [],
                    "improvement_areas": [],
                    "evaluator": evaluator_name,
                    "evaluated_at": evaluated_at,
                    "total_score": 0.0,
                    "cutoff": cutoff,
                    "passed": False
                })
    else:
        target_default = float(overall_marks if overall_marks is not None else 75.0)
        legacy_map = {}
        if legacy_student_evals:
            for se in legacy_student_evals:
                se_data = se.model_dump() if hasattr(se, "model_dump") else dict(se)
                legacy_map[se_data.get("student_id")] = se_data

        for s_id, s_info in active_students.items():
            se = legacy_map.get(s_id)
            student_score = float(se.get("marks", target_default)) if se else target_default
            s_criteria = []
            cur_sum = 0.0
            for c in stage_rubric:
                max_m = c["max_marks"]
                awarded = round((student_score / 100.0) * max_m, 2)
                cur_sum += awarded
                s_criteria.append({"name": c["name"], "max_marks": max_m, "awarded_marks": min(awarded, max_m)})
            diff = round(student_score - cur_sum, 2)
            if diff != 0 and s_criteria:
                s_criteria[0]["awarded_marks"] = max(0.0, min(s_criteria[0]["max_marks"], round(s_criteria[0]["awarded_marks"] + diff, 2)))
            total = round(sum(c["awarded_marks"] for c in s_criteria), 2)
            feedback = se.get("individual_feedback") if se else "Evaluation completed."
            individual_data.append({
                "student_id": s_id,
                "student_name": s_info.get("student_name", "Student"),
                "criteria": s_criteria,
                "feedback": feedback,
                "strengths": [],
                "improvement_areas": [],
                "evaluator": evaluator_name,
                "evaluated_at": evaluated_at,
                "total_score": total,
                "cutoff": cutoff,
                "passed": total >= cutoff
            })

    return individual_data

def review_is_locked(review: dict) -> bool:
    deadline = review.get("edit_deadline")
    if not deadline:
        return False
    try:
        dt = datetime.fromisoformat(str(deadline).replace("Z", "+00:00"))
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)
        return datetime.now(timezone.utc) >= dt
    except (ValueError, TypeError):
        return False

async def record_review_history(review_id: str, project_id: str, user: UserResponse, action: str, old_value: Any, new_value: Any, reason: Optional[str] = None):
    await get_collection("review_history").insert_one({
        "_id": f"rh-{uuid.uuid4().hex[:10]}",
        "review_id": review_id,
        "project_id": project_id,
        "action": action,
        "old_value": old_value,
        "new_value": new_value,
        "user_id": user.id,
        "user": user.full_name,
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "reason": reason,
    })

REVIEW_STAGES_CONFIG = [
    {
        "stage": 0,
        "type": ReviewType.REVIEW_0,
        "title": "Review 0: Project Title & Initial Proposal Submission",
        "description": "Problem statement, domain, objectives, proposed solution, team and tech stack defense.",
        "default_criteria": ["Problem Definition & Novelty", "Proposed Solution Feasibility", "Domain & Scope Clarity", "Team Composition & Workload"],
        "default_checklist": [
            "Project Title Selection",
            "Problem Statement Formulation",
            "Domain & Sub-domain Definition",
            "Objectives & Proposed Solution",
            "Team Composition & Roles",
            "Proposed Technology Stack",
            "Preferred Guide/Mentor Selection"
        ],
        "default_venue": "Online Coordinator Review Portal"
    },
    {
        "stage": 1,
        "type": ReviewType.REVIEW_1,
        "title": "Review 1: Literature Survey & Project Planning",
        "description": "Review of literature, existing systems vs research gaps, methodology and project planning.",
        "default_criteria": ["Technical Progress", "Documentation", "Implementation", "Testing", "Student Contribution"],
        "default_checklist": [
            "Literature Survey",
            "Existing System",
            "Proposed System",
            "Problem Statement",
            "Objectives",
            "Methodology",
            "References"
        ],
        "default_venue": "CSE Smart Seminar Hall 101"
    },
    {
        "stage": 2,
        "type": ReviewType.REVIEW_2,
        "title": "Review 2: Requirements, Analysis & System Design",
        "description": "Functional/non-functional requirements, high-level architecture, module & database design.",
        "default_criteria": ["Technical Progress", "Documentation", "Implementation", "Testing", "Student Contribution"],
        "default_checklist": [
            "SRS",
            "Architecture Diagram",
            "Database Design",
            "Module Design",
            "UI Prototype"
        ],
        "default_venue": "CSE Project Lab 2"
    },
    {
        "stage": 3,
        "type": ReviewType.REVIEW_3,
        "title": "Review 3: Implementation / Development Progress",
        "description": "Core module coding, API integration, GitHub repository activity, and individual contributions.",
        "default_criteria": ["Technical Progress", "Documentation", "Implementation", "Testing", "Student Contribution"],
        "default_checklist": [
            "Working Prototype",
            "Source Code",
            "Module Completion",
            "Individual Contribution",
            "Integration"
        ],
        "default_venue": "CSE Systems Lab 3"
    },
    {
        "stage": 4,
        "type": ReviewType.REVIEW_4,
        "title": "Review 4: Testing, Validation & Results",
        "description": "Test suites, bug remediation, empirical validation, performance metrics and verification.",
        "default_criteria": ["Technical Progress", "Documentation", "Implementation", "Testing", "Student Contribution"],
        "default_checklist": [
            "Test Cases",
            "Test Results",
            "Accuracy/Performance Results",
            "Bug Report",
            "Validation"
        ],
        "default_venue": "CSE Evaluation Room 104"
    },
    {
        "stage": 5,
        "type": ReviewType.REVIEW_5,
        "title": "Review 5: Final Implementation & Documentation",
        "description": "Full end-to-end implementation, comprehensive thesis/report, UI verification and readiness.",
        "default_criteria": ["Technical Progress", "Documentation", "Implementation", "Testing", "Student Contribution"],
        "default_checklist": [
            "Complete Implementation",
            "Documentation",
            "Results",
            "GitHub Repository where applicable"
        ],
        "default_venue": "CSE Department Auditorium"
    },
    {
        "stage": 6,
        "type": ReviewType.REVIEW_6,
        "title": "Review 6: Final Review / Demonstration / Presentation / Viva",
        "description": "Comprehensive project viva voce, final demonstration, individual contribution defense.",
        "default_criteria": ["Technical Progress", "Documentation", "Implementation", "Testing", "Student Contribution"],
        "default_checklist": [
            "Final Report",
            "Final Demo",
            "Presentation",
            "Viva",
            "Final Evaluation"
        ],
        "default_venue": "Central Academic Defense Hall"
    }
]

class ConflictCheckRequest(BaseModel):
    scheduled_date: str
    scheduled_time: Optional[str] = "10:00 AM"
    panel_members: List[str] = []
    project_id: Optional[str] = None
    review_id: Optional[str] = None

class CorrectionRequestPayload(BaseModel):
    student_id: str
    requested_new_score: float = Field(..., ge=0, le=100)
    reason: str = Field(..., min_length=3)

class CorrectionDecisionPayload(BaseModel):
    decision: str
    remarks: Optional[str] = None

def calculate_rating(score: float) -> str:
    if score >= 90.0:
        return "EXCELLENT"
    elif score >= 75.0:
        return "GOOD"
    elif score >= 60.0:
        return "SATISFACTORY"
    elif score >= 40.0:
        return "NEEDS_IMPROVEMENT"
    else:
        return "UNSATISFACTORY"

async def check_scheduling_conflict(
    scheduled_date: str, 
    scheduled_time: Optional[str], 
    panel_members: List[str], 
    exclude_review_id: Optional[str] = None
) -> Optional[Dict[str, Any]]:
    if not scheduled_date or not scheduled_time:
        return None
    reviews_coll = get_collection("reviews")
    clean_date = scheduled_date.split("T")[0]
    
    # Query reviews on same date and time that are active
    cursor = reviews_coll.find({
        "scheduled_time": scheduled_time,
        "status": {"$nin": ["Rejected", "Archived"]}
    })
    
    async for other in cursor:
        if exclude_review_id and str(other.get("_id")) == str(exclude_review_id):
            continue
        other_date = str(other.get("scheduled_date", "")).split("T")[0]
        if other_date != clean_date:
            continue
            
        other_panel = other.get("panel_members", [])
        overlap = []
        for p1 in panel_members:
            p1_clean = p1.split("(")[0].strip().lower()
            for p2 in other_panel:
                p2_clean = p2.split("(")[0].strip().lower()
                if p1_clean and p2_clean and (p1_clean == p2_clean or p1_clean in p2_clean or p2_clean in p1_clean):
                    overlap.append(p1)
                    break

        if overlap:
            return {
                "conflict": True,
                "message": f"Scheduling Conflict: Faculty panel member(s) {', '.join(overlap)} already scheduled for another review on {clean_date} at {scheduled_time}.",
                "conflicting_review_id": str(other.get("_id")),
                "conflicting_title": other.get("title"),
                "conflicting_project": other.get("project_id"),
                "overlapping_members": list(overlap)
            }
    return None

def compute_reviews_locking(reviews_list: List[dict], project_doc: Optional[dict] = None) -> Dict[str, tuple]:
    r0_approved = False
    if project_doc and project_doc.get("review_0_approved"):
        r0_approved = True

    status_by_stage = {}
    for r in reviews_list:
        stg = int(r.get("review_stage", 0))
        st = r.get("status")
        status_by_stage[stg] = st
        if stg == 0 and st in ["Approved", "Completed"]:
            r0_approved = True

    locking_map = {}
    for r in reviews_list:
        r_id = str(r.get("_id") or r.get("id"))
        stg = int(r.get("review_stage", 0))

        if stg == 0:
            locking_map[r_id] = (False, None)
        elif stg == 1:
            if r0_approved:
                locking_map[r_id] = (False, None)
            else:
                locking_map[r_id] = (True, "Review 0 project proposal has not yet been validated and approved by the HOD.")
        else:
            prev_stg = stg - 1
            prev_status = status_by_stage.get(prev_stg)
            if prev_status in ["Completed", "Approved"]:
                locking_map[r_id] = (False, None)
            else:
                locking_map[r_id] = (True, f"Review {prev_stg} has not yet been evaluated and approved.")

    return locking_map

def serialize_review(
    r: dict, 
    project_title: Optional[str] = None, 
    is_locked: bool = False, 
    lock_reason: Optional[str] = None
) -> ReviewResponse:
    scoring_data = []
    for sc in r.get("scoring_breakdown", []):
        if isinstance(sc, dict):
            scoring_data.append(ScoringCriterion(**sc))
        elif isinstance(sc, ScoringCriterion):
            scoring_data.append(sc)

    if not scoring_data:
        scoring_data = [
            ScoringCriterion(name="Technical Progress", max_marks=20.0, awarded_marks=0.0),
            ScoringCriterion(name="Documentation", max_marks=20.0, awarded_marks=0.0),
            ScoringCriterion(name="Implementation", max_marks=20.0, awarded_marks=0.0),
            ScoringCriterion(name="Testing", max_marks=20.0, awarded_marks=0.0),
            ScoringCriterion(name="Student Contribution", max_marks=20.0, awarded_marks=0.0),
        ]

    student_evals = []
    for se in r.get("student_evaluations", []):
        if isinstance(se, dict):
            student_evals.append(StudentEvaluation(**se))
        elif isinstance(se, StudentEvaluation):
            student_evals.append(se)

    rt_val = r.get("review_type", "Review 0")
    try:
        review_type_enum = ReviewType(rt_val)
    except Exception:
        review_type_enum = ReviewType.REVIEW_0

    rs_val = r.get("status", "Not Started")
    try:
        review_status_enum = ReviewStatus(rs_val)
    except Exception:
        review_status_enum = ReviewStatus.NOT_STARTED

    # Fallback checklist if not yet populated
    stage = int(r.get("review_stage", 0))
    cfg_match = next((c for c in REVIEW_STAGES_CONFIG if c["stage"] == stage), None)
    default_chk = cfg_match["default_checklist"] if cfg_match else []
    checklist = r.get("checklist") or default_chk

    return ReviewResponse(
        id=str(r.get("_id") or r.get("id")),
        project_id=r["project_id"],
        review_stage=stage,
        review_type=review_type_enum,
        title=r.get("title", ""),
        scheduled_date=r.get("scheduled_date", ""),
        scheduled_time=r.get("scheduled_time", "10:00 AM"),
        venue=r.get("venue", "Seminar Hall 2"),
        panel_members=r.get("panel_members", []),
        evaluation_criteria=r.get("evaluation_criteria", []),
        scoring_breakdown=scoring_data,
        status=review_status_enum,
        max_marks=r.get("max_marks", 100.0),
        overall_marks=r.get("overall_marks"),
        rating=r.get("rating"),
        decision=r.get("decision"),
        progress_percentage=r.get("progress_percentage", 0.0),
        checklist=checklist,
        checklist_completed=r.get("checklist_completed", []),
        completed_items=r.get("completed_items", []),
        needs_improvement=r.get("needs_improvement", []),
        strengths=r.get("strengths", []),
        weaknesses=r.get("weaknesses", []),
        required_improvements=r.get("required_improvements", []),
        reviewer_comments=r.get("reviewer_comments") or r.get("overall_feedback"),
        next_action=r.get("next_action"),
        next_review_date=r.get("next_review_date"),
        overall_feedback=r.get("overall_feedback"),
        student_evaluations=student_evals,
        individual_evaluations=r.get("individual_evaluations", []),
        cutoff=float(r.get("cutoff", 50.0)),
        completed_at=r.get("completed_at"),
        edit_deadline=r.get("edit_deadline"),
        guide_hod_remarks=r.get("guide_hod_remarks"),
        previous_review=r.get("previous_review"),
        submission_details=r.get("submission_details"),
        guide_decision=r.get("guide_decision"),
        guide_rating=r.get("guide_rating"),
        guide_comments=r.get("guide_comments"),
        guide_evaluated_at=r.get("guide_evaluated_at"),
        guide_evaluated_by=r.get("guide_evaluated_by"),
        hod_validation_status=r.get("hod_validation_status"),
        hod_comments=r.get("hod_comments"),
        hod_validated_at=r.get("hod_validated_at"),
        hod_validated_by=r.get("hod_validated_by"),
        coordinator_approval_status=r.get("coordinator_approval_status"),
        coordinator_comments=r.get("coordinator_comments"),
        coordinator_decided_at=r.get("coordinator_decided_at"),
        coordinator_name=r.get("coordinator_name"),
        evaluated_by=r.get("evaluated_by"),
        evaluated_at=r.get("evaluated_at"),
        rescheduling_history=r.get("rescheduling_history", []),
        is_locked=is_locked or review_is_locked(r),
        lock_reason=lock_reason,
        notes=r.get("notes"),
        created_at=str(r.get("created_at", "")),
        updated_at=r.get("updated_at"),
        project_title=project_title,
        project_code=r["project_id"]
    )

async def ensure_project_reviews_exist(project_id: str, project_doc: dict):
    reviews_coll = get_collection("reviews")
    # Normalize legacy documents in place without deleting existing evaluation data.
    for legacy_review in await reviews_coll.find({"project_id": project_id}).to_list(20):
        stage = int(legacy_review.get("review_stage", 0))
        rubric = rubric_for_stage(stage) if stage in REVIEW_RUBRICS else []
        if rubric and (legacy_review.get("evaluation_criteria") != [item["name"] for item in rubric] or not legacy_review.get("cutoff")):
            await reviews_coll.update_one(
                {"_id": legacy_review["_id"]},
                {"$set": {"evaluation_criteria": [item["name"] for item in rubric], "scoring_breakdown": legacy_review.get("scoring_breakdown") or rubric, "cutoff": 50.0}}
            )
    count = await reviews_coll.count_documents({"project_id": project_id})
    if count >= 7:
        return

    existing_stages = await reviews_coll.distinct("review_stage", {"project_id": project_id})
    
    base_dates = [
        ("2026-01-20T10:00:00Z", "10:00 AM"),
        ("2026-02-15T11:00:00Z", "11:00 AM"),
        ("2026-03-10T10:30:00Z", "10:30 AM"),
        ("2026-03-28T14:00:00Z", "02:00 PM"),
        ("2026-04-18T10:00:00Z", "10:00 AM"),
        ("2026-05-05T11:00:00Z", "11:00 AM"),
        ("2026-05-20T09:30:00Z", "09:30 AM")
    ]

    p_guide = project_doc.get("guide_name") or "Faculty Guide"
    p_coord = project_doc.get("coordinator_name") or "Project Coordinator"

    now_iso = datetime.now(timezone.utc).isoformat()
    docs_to_insert = []
    
    for cfg in REVIEW_STAGES_CONFIG:
        stage = cfg["stage"]
        if stage in existing_stages:
            continue

        s_date, s_time = base_dates[stage] if stage < len(base_dates) else ("2026-05-30T10:00:00Z", "10:00 AM")
        
        init_status = ReviewStatus.NOT_STARTED.value
        coord_status = None
        
        if stage == 0:
            if project_doc.get("status") in ["Approved", "In Progress", "Needs Attention", "At Risk", "Completed"]:
                init_status = ReviewStatus.APPROVED.value
                coord_status = "APPROVED"
            else:
                init_status = ReviewStatus.SUBMITTED.value
                coord_status = "PENDING"
        elif stage == 1 and project_doc.get("status") in ["Approved", "In Progress"]:
            init_status = ReviewStatus.SCHEDULED.value

        doc = {
            "_id": f"rev-{project_id.lower()}-s{stage}",
            "project_id": project_id,
            "review_stage": stage,
            "review_type": cfg["type"].value,
            "title": cfg["title"],
            "scheduled_date": s_date,
            "scheduled_time": s_time,
            "venue": cfg["default_venue"],
            "panel_members": [p_coord, p_guide],
            "evaluation_criteria": [name for name, _ in REVIEW_RUBRICS[stage]],
            "checklist": cfg.get("default_checklist", []),
            "checklist_completed": [],
            "scoring_breakdown": rubric_for_stage(stage),
            "status": init_status,
            "max_marks": 100.0,
            "overall_marks": None,
            "rating": None,
            "decision": None,
            "progress_percentage": 0.0,
            "completed_items": [],
            "needs_improvement": [],
            "strengths": [],
            "weaknesses": [],
            "required_improvements": [],
            "reviewer_comments": None,
            "next_action": None,
            "next_review_date": None,
            "overall_feedback": None,
            "student_evaluations": [],
            "individual_evaluations": [],
            "cutoff": 50.0,
            "submission_details": {
                "project_title": project_doc.get("title"),
                "problem_statement": project_doc.get("problem_statement") or project_doc.get("description"),
                "proposed_solution": project_doc.get("proposed_solution") or "Modular software framework with AI capability",
                "domain": project_doc.get("domain"),
                "objectives": project_doc.get("objectives") or ["Develop prototype", "Validate accuracy", "Publish evaluation benchmarks"],
                "team_members": [],
                "guide_name": p_guide,
                "expected_outcome": project_doc.get("expected_outcome") or "Production-ready deployable capstone project with technical documentation",
                "initial_technology_stack": project_doc.get("technology_stack") or ["Python", "FastAPI", "React", "MongoDB"],
                "initial_submission_date": s_date,
                "submitted_at": s_date if stage == 0 else None
            },
            "coordinator_approval_status": coord_status,
            "coordinator_comments": "Proposal approved for academic capstone execution." if coord_status == "APPROVED" else None,
            "coordinator_decided_at": now_iso if coord_status == "APPROVED" else None,
            "coordinator_name": p_coord,
            "evaluated_by": p_guide if init_status == ReviewStatus.COMPLETED.value else None,
            "evaluated_at": now_iso if init_status == ReviewStatus.COMPLETED.value else None,
            "rescheduling_history": [],
            "notes": cfg["description"],
            "created_at": now_iso
        }
        docs_to_insert.append(doc)

    if docs_to_insert:
        await reviews_coll.insert_many(docs_to_insert)

@router.post("/check-conflict")
async def api_check_conflict(req: ConflictCheckRequest, current_user: UserResponse = Depends(get_current_user)):
    conflict = await check_scheduling_conflict(
        scheduled_date=req.scheduled_date,
        scheduled_time=req.scheduled_time,
        panel_members=req.panel_members,
        exclude_review_id=req.review_id
    )
    if conflict:
        return conflict
    return {"conflict": False, "message": "No scheduling conflicts detected."}

@router.get("/", response_model=List[ReviewResponse])
async def list_all_reviews(
    project_id: Optional[str] = None,
    review_status: Optional[str] = Query(None, alias="status"),
    current_user: UserResponse = Depends(get_current_user)
):
    reviews_coll = get_collection("reviews")
    projects_coll = get_collection("projects")
    
    project_doc = None
    if project_id:
        project_doc = await projects_coll.find_one({"$or": [{"project_id": project_id}, {"_id": project_id}]})
        if project_doc:
            await ensure_project_reviews_exist(project_doc.get("project_id", project_id), project_doc)

    query = {}
    if project_id:
        query["project_id"] = project_id
    if review_status and review_status != "ALL":
        query["status"] = review_status
        
    cursor = reviews_coll.find(query).sort([("project_id", 1), ("review_stage", 1)])
    reviews = await cursor.to_list(300)
    
    projects = await projects_coll.find({}).to_list(300)
    p_map = {p.get("project_id", p.get("_id")): p for p in projects}

    role = current_user.role.value if hasattr(current_user.role, "value") else str(current_user.role)
    if role == UserRole.STUDENT.value:
        student_projects = await get_collection("teams").distinct("project_id", {"members.student_id": current_user.id})
        reviews = [r for r in reviews if r.get("project_id") in student_projects]
    elif role == UserRole.PROJECT_GUIDE.value:
        reviews = [r for r in reviews if p_map.get(r.get("project_id"), {}).get("guide_id") in [current_user.id, str(current_user.id)]]

    # Compute locking per project
    locking_map = compute_reviews_locking(reviews, project_doc)
    by_stage = {int(item.get("review_stage", 0)): item for item in reviews}

    serialized = []
    for review in reviews:
        previous = by_stage.get(int(review.get("review_stage", 0)) - 1)
        review_copy = dict(review)
        if previous:
            review_copy["previous_review"] = {"review_stage": previous.get("review_stage"), "score": previous.get("overall_marks"), "feedback": previous.get("overall_feedback") or previous.get("reviewer_comments"), "required_improvements": previous.get("required_improvements", [])}
        serialized.append(serialize_review(review_copy, p_map.get(review["project_id"], {}).get("title") if p_map.get(review["project_id"]) else None, is_locked=locking_map.get(str(review.get("_id")), (False, None))[0], lock_reason=locking_map.get(str(review.get("_id")), (False, None))[1]))
    return serialized

@router.get("/project/{project_id}", response_model=List[ReviewResponse])
async def get_project_reviews(project_id: str, current_user: UserResponse = Depends(get_current_user)):
    projects_coll = get_collection("projects")
    p = await projects_coll.find_one({"$or": [{"project_id": project_id}, {"_id": project_id}]})
    if p:
        p_code = p.get("project_id", project_id)
        await ensure_project_reviews_exist(p_code, p)
        return await list_all_reviews(project_id=p_code, review_status=None, current_user=current_user)
    return await list_all_reviews(project_id=project_id, review_status=None, current_user=current_user)

@router.get("/{review_id}", response_model=ReviewResponse)
async def get_review_by_id(review_id: str, current_user: UserResponse = Depends(get_current_user)):
    reviews_coll = get_collection("reviews")
    r = await reviews_coll.find_one({"_id": review_id})
    if not r:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Review not found")
        
    p = await get_collection("projects").find_one({"$or": [{"project_id": r["project_id"]}, {"_id": r["project_id"]}]})
    all_revs = await reviews_coll.find({"project_id": r["project_id"]}).sort("review_stage", 1).to_list(50)
    locking_map = compute_reviews_locking(all_revs, p)
    locked, reason = locking_map.get(review_id, (False, None))

    stage = int(r.get("review_stage", 0))
    by_stage = {int(item.get("review_stage", 0)): item for item in all_revs}
    review_copy = dict(r)
    if stage > 0:
        prev = by_stage.get(stage - 1)
        if prev:
            review_copy["previous_review"] = {
                "review_stage": prev.get("review_stage"),
                "score": prev.get("overall_marks"),
                "feedback": prev.get("overall_feedback") or prev.get("reviewer_comments"),
                "required_improvements": prev.get("required_improvements", [])
            }

    return serialize_review(review_copy, p.get("title") if p else None, is_locked=locked, lock_reason=reason)

@router.post("/", response_model=ReviewResponse, status_code=status.HTTP_201_CREATED)
async def schedule_additional_review(
    review_in: ReviewCreate,
    current_user: UserResponse = Depends(require_faculty)
):
    reviews_coll = get_collection("reviews")
    projects_coll = get_collection("projects")
    
    project = await projects_coll.find_one({"$or": [{"project_id": review_in.project_id}, {"_id": review_in.project_id}]})
    if not project:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Project not found")

    new_id = f"rev-{uuid.uuid4().hex[:8]}"
    criteria = review_in.evaluation_criteria or [
        "Technical Progress",
        "Documentation",
        "Implementation",
        "Testing",
        "Student Contribution"
    ]
    scoring = [ScoringCriterion(name=c, max_marks=20.0, awarded_marks=0.0).model_dump() for c in criteria]

    now_iso = datetime.now(timezone.utc).isoformat()
    doc = {
        "_id": new_id,
        "project_id": review_in.project_id,
        "review_stage": review_in.review_stage,
        "review_type": review_in.review_type.value,
        "title": review_in.title.strip(),
        "scheduled_date": review_in.scheduled_date,
        "scheduled_time": review_in.scheduled_time or "10:00 AM",
        "venue": review_in.venue or "Seminar Hall 2 / Online Panel",
        "panel_members": review_in.panel_members or [current_user.full_name],
        "evaluation_criteria": criteria,
        "checklist": review_in.checklist or [],
        "checklist_completed": [],
        "scoring_breakdown": scoring,
        "status": ReviewStatus.SCHEDULED.value,
        "max_marks": review_in.max_marks or 100.0,
        "overall_marks": None,
        "rating": None,
        "decision": None,
        "progress_percentage": 0.0,
        "completed_items": [],
        "needs_improvement": [],
        "strengths": [],
        "weaknesses": [],
        "required_improvements": [],
        "reviewer_comments": None,
        "next_action": None,
        "next_review_date": None,
        "overall_feedback": None,
        "student_evaluations": [],
        "submission_details": None,
        "coordinator_approval_status": None,
        "rescheduling_history": [],
        "notes": review_in.notes,
        "created_at": now_iso
    }
    await reviews_coll.insert_one(doc)

    await notify_team_members(
        project_id=review_in.project_id,
        title=f"New Review Scheduled: {review_in.title}",
        message=f"Review scheduled on {review_in.scheduled_date} at {doc['venue']}.",
        notif_type="Review Scheduled",
        link=f"/projects/{review_in.project_id}?tab=reviews"
    )

    await log_project_activity(
        project_id=review_in.project_id,
        event_type="REVIEW_SCHEDULED",
        description=f"{review_in.title} scheduled for {review_in.scheduled_date} at {doc['venue']}.",
        user_name=current_user.full_name,
        user_role=current_user.role.value
    )

    return serialize_review(doc, project.get("title"))

@router.put("/{review_id}", response_model=ReviewResponse)
async def update_review_schedule(
    review_id: str,
    update_in: ReviewUpdate,
    force: bool = False,
    current_user: UserResponse = Depends(require_faculty)
):
    reviews_coll = get_collection("reviews")
    review = await reviews_coll.find_one({"_id": review_id})
    if not review:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Review not found")

    old_date = review.get("scheduled_date")
    old_time = review.get("scheduled_time")
    new_date = update_in.scheduled_date or old_date
    new_time = update_in.scheduled_time or old_time
    panel = update_in.panel_members or review.get("panel_members", [])

    is_rescheduling = (update_in.scheduled_date and update_in.scheduled_date != old_date) or \
                      (update_in.scheduled_time and update_in.scheduled_time != old_time)

    # Conflict check
    if is_rescheduling and not force:
        conflict = await check_scheduling_conflict(
            scheduled_date=new_date,
            scheduled_time=new_time,
            panel_members=panel,
            exclude_review_id=review_id
        )
        if conflict:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=conflict["message"]
            )

    update_dict = {k: v for k, v in update_in.model_dump().items() if v is not None and k != "reschedule_reason"}
    if "status" in update_dict and hasattr(update_dict["status"], "value"):
        update_dict["status"] = update_dict["status"].value

    now_iso = datetime.now(timezone.utc).isoformat()
    update_dict["updated_at"] = now_iso

    # Append to rescheduling history if dates shifted
    if is_rescheduling:
        resched_record = {
            "previous_date": str(old_date),
            "previous_time": str(old_time),
            "new_date": str(new_date),
            "new_time": str(new_time),
            "changed_by": current_user.id,
            "changed_by_name": current_user.full_name,
            "changed_at": now_iso,
            "reason": update_in.reschedule_reason or "Department Academic Scheduling Re-alignment"
        }
        resched_list = review.get("rescheduling_history", [])
        resched_list.append(resched_record)
        update_dict["rescheduling_history"] = resched_list

    await reviews_coll.update_one({"_id": review_id}, {"$set": update_dict})

    updated_review = await reviews_coll.find_one({"_id": review_id})
    p_code = updated_review["project_id"]

    # Notify team and guides
    date_str = updated_review.get('scheduled_date', '')
    time_str = updated_review.get('scheduled_time', '')
    venue_str = updated_review.get('venue', '')

    if is_rescheduling:
        notif_msg = f"{updated_review.get('title')} has been rescheduled from {old_date} {old_time} to {new_date} {new_time}. Reason: {update_in.reschedule_reason or 'Schedule updated by ' + current_user.full_name}."
        await notify_team_members(
            project_id=p_code,
            title=f"Review Rescheduled: {updated_review.get('title')}",
            message=notif_msg,
            notif_type="Review Rescheduled",
            link=f"/projects/{p_code}?tab=reviews"
        )
        await notify_guide_and_coordinator(
            project_id=p_code,
            title=f"Review Rescheduled: {updated_review.get('title')}",
            message=notif_msg,
            notif_type="Review Rescheduled",
            link=f"/projects/{p_code}?tab=reviews"
        )
        await log_project_activity(
            project_id=p_code,
            event_type="REVIEW_RESCHEDULED",
            description=notif_msg,
            user_name=current_user.full_name,
            user_role=current_user.role.value
        )
    else:
        await log_project_activity(
            project_id=p_code,
            event_type="REVIEW_UPDATED",
            description=f"{updated_review.get('title')} details updated.",
            user_name=current_user.full_name,
            user_role=current_user.role.value
        )

    project = await get_collection("projects").find_one({"$or": [{"project_id": p_code}, {"_id": p_code}]})
    return serialize_review(updated_review, project.get("title") if project else None)

@router.put("/{review_id}/submit", response_model=ReviewResponse)
async def submit_review_deliverable(
    review_id: str,
    payload: ReviewSubmitPayload,
    current_user: UserResponse = Depends(get_current_user)
):
    reviews_coll = get_collection("reviews")
    projects_coll = get_collection("projects")
    review = await reviews_coll.find_one({"_id": review_id})
    if not review:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Review not found")

    p_code = review["project_id"]
    project = await projects_coll.find_one({"$or": [{"project_id": p_code}, {"_id": p_code}]})
    
    # Check locking
    all_revs = await reviews_coll.find({"project_id": p_code}).sort("review_stage", 1).to_list(50)
    locking_map = compute_reviews_locking(all_revs, project)
    is_locked, lock_reason = locking_map.get(review_id, (False, None))
    if is_locked:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=f"This review stage is currently locked. Reason: {lock_reason}"
        )

    sub_data = payload.submission_details.model_dump()
    now_iso = datetime.now(timezone.utc).isoformat()
    sub_data["submitted_at"] = now_iso
    sub_data["submitted_by"] = current_user.full_name

    new_status = ReviewStatus.SUBMITTED.value
    coordinator_approval = "PENDING" if review.get("review_stage") == 0 else review.get("coordinator_approval_status")

    await reviews_coll.update_one(
        {"_id": review_id},
        {
            "$set": {
                "submission_details": sub_data,
                "status": new_status,
                "coordinator_approval_status": coordinator_approval,
                "updated_at": now_iso
            }
        }
    )

    # If Review 0, update project proposal fields & status
    if review.get("review_stage") == 0:
        p_update = {
            "status": "Title Submitted",
            "updated_at": now_iso
        }
        if sub_data.get("project_title"):
            p_update["title"] = sub_data["project_title"]
        if sub_data.get("problem_statement"):
            p_update["problem_statement"] = sub_data["problem_statement"]
        if sub_data.get("proposed_solution"):
            p_update["proposed_solution"] = sub_data["proposed_solution"]
        if sub_data.get("domain"):
            p_update["domain"] = sub_data["domain"]
        if sub_data.get("objectives"):
            p_update["objectives"] = sub_data["objectives"]
        if sub_data.get("initial_technology_stack"):
            p_update["technology_stack"] = sub_data["initial_technology_stack"]
        if sub_data.get("expected_outcome"):
            p_update["expected_outcome"] = sub_data["expected_outcome"]

        await projects_coll.update_one({"$or": [{"project_id": p_code}, {"_id": p_code}]}, {"$set": p_update})

        await notify_guide_and_coordinator(
            project_id=p_code,
            title="Review 0: Project Title & Proposal Submitted",
            message=f"Team submitted Review 0 proposal for '{sub_data.get('project_title') or p_code}'. Guide evaluation is now required.",
            notif_type="Project Submission",
            link=f"/projects/{p_code}?tab=reviews"
        )
    else:
        await notify_guide_and_coordinator(
            project_id=p_code,
            title=f"Review {review.get('review_stage')} Deliverables Submitted",
            message=f"{current_user.full_name} submitted deliverable documentation for {review.get('title')}.",
            notif_type="Review Submitted",
            link=f"/projects/{p_code}?tab=reviews"
        )

    await log_project_activity(
        project_id=p_code,
        event_type="REVIEW_SUBMITTED",
        description=f"Deliverables submitted for {review.get('title')} by {current_user.full_name}.",
        user_name=current_user.full_name,
        user_role=current_user.role.value
    )

    updated = await reviews_coll.find_one({"_id": review_id})
    p = await projects_coll.find_one({"$or": [{"project_id": p_code}, {"_id": p_code}]})
    return serialize_review(updated, p.get("title") if p else None)

@router.put("/{review_id}/guide-evaluate", response_model=ReviewResponse)
async def guide_evaluate_review_0(
    review_id: str,
    payload: Review0GuideEvaluation,
    current_user: UserResponse = Depends(require_faculty)
):
    """
    Project Guide evaluates Review 0 (Project Title Selection / Initial Proposal).
    Enters score, rating, decision, strengths, weaknesses, improvement areas, comments.
    Submits evaluation for HOD validation.
    """
    reviews_coll = get_collection("reviews")
    projects_coll = get_collection("projects")
    review = await reviews_coll.find_one({"_id": review_id})
    if not review:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Review not found")

    p_code = review["project_id"]
    if review_is_locked(review):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Review Locked: the five-day edit deadline has passed."
        )

    if current_user.role == UserRole.PROJECT_GUIDE:
        p_chk = await projects_coll.find_one({"$or": [{"project_id": p_code}, {"_id": p_code}]})
        if p_chk and str(p_chk.get("guide_id")) != str(current_user.id):
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="You are not the assigned guide for this project.")

    now_iso = datetime.now(timezone.utc).isoformat()
    team = await get_collection("teams").find_one({"project_id": p_code})
    active_students = {m.get("student_id"): m for m in (team or {}).get("members", []) if not m.get("removed_at") and not m.get("is_former")}
    
    cutoff = float(payload.cutoff if payload.cutoff is not None else review.get("cutoff", 50.0))
    individual_data = create_individual_evaluations(
        stage=0,
        active_students=active_students,
        eval_in_individual=payload.individual_evaluations,
        legacy_student_evals=None,
        overall_marks=payload.overall_score,
        cutoff=cutoff,
        evaluator_name=current_user.full_name,
        evaluated_at=now_iso
    )
    average_score = round(sum(item["total_score"] for item in individual_data) / len(individual_data), 2) if individual_data else payload.overall_score

    update_fields = {
        "overall_marks": average_score,
        "rating": payload.rating.upper(),
        "decision": payload.decision.upper(),
        "guide_decision": payload.decision.upper(),
        "guide_rating": payload.rating.upper(),
        "guide_comments": payload.comments,
        "guide_evaluated_by": current_user.full_name,
        "guide_evaluated_at": now_iso,
        "strengths": payload.strengths,
        "weaknesses": payload.weaknesses,
        "needs_improvement": payload.improvement_areas,
        "required_improvements": payload.required_changes,
        "individual_evaluations": individual_data,
        "cutoff": payload.cutoff,
        "reviewer_comments": payload.comments,
        "overall_feedback": f"Recommendation: {payload.recommendation}. {payload.comments}" if payload.recommendation else payload.comments,
        "status": ReviewStatus.UNDER_REVIEW.value,
        "hod_validation_status": "PENDING",
        "updated_at": now_iso
    }

    await reviews_coll.update_one({"_id": review_id}, {"$set": update_fields})

    # Update project status to HOD_VALIDATION
    await projects_coll.update_one(
        {"$or": [{"project_id": p_code}, {"_id": p_code}]},
        {
            "$set": {
                "status": "HOD Validation",
                "guide_review_status": payload.decision.upper(),
                "guide_rating": payload.rating.upper(),
                "guide_remarks": payload.comments,
                "guide_reviewed_at": now_iso,
                "updated_at": now_iso
            }
        }
    )

    # Notify HOD and Coordinator
    await notify_guide_and_coordinator(
        project_id=p_code,
        title="Review 0 Awaiting HOD Validation",
        message=f"Guide {current_user.full_name} evaluated Review 0 ({payload.decision}). Awaiting departmental HOD validation.",
        notif_type="HOD Validation Required",
        link=f"/projects/{p_code}?tab=reviews"
    )

    await log_project_activity(
        project_id=p_code,
        event_type="GUIDE_REVIEWED",
        description=f"Guide {current_user.full_name} evaluated Review 0: {payload.decision} ({payload.overall_score}/100, {payload.rating}).",
        user_name=current_user.full_name,
        user_role=current_user.role.value
    )

    updated = await reviews_coll.find_one({"_id": review_id})
    p = await projects_coll.find_one({"$or": [{"project_id": p_code}, {"_id": p_code}]})
    return serialize_review(updated, p.get("title") if p else None)

@router.put("/{review_id}/hod-validation", response_model=ReviewResponse)
async def hod_validation(
    review_id: str,
    payload: HODValidationPayload,
    current_user: UserResponse = Depends(require_faculty)
):
    """
    HOD (or Department Admin / Coordinator) performs final departmental validation for Review 0.
    Upon APPROVAL:
    - Review 0 is officially Approved.
    - Project status becomes 'In Progress' / 'Approved' with review_0_approved = True.
    - Project Registration Sheet becomes available.
    - Review 1 unlocks!
    """
    reviews_coll = get_collection("reviews")
    projects_coll = get_collection("projects")
    review = await reviews_coll.find_one({"_id": review_id})
    if not review:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Review not found")

    p_code = review["project_id"]
    decision = payload.decision.upper()
    now_iso = datetime.now(timezone.utc).isoformat()

    if decision in ["APPROVE", "APPROVED", "APPROVE_WITH_CHANGES"]:
        r_status = ReviewStatus.APPROVED.value
        h_status = "APPROVED"
        completed_at = datetime.now(timezone.utc)

        await reviews_coll.update_one(
            {"_id": review_id},
            {
                "$set": {
                    "status": r_status,
                    "hod_validation_status": h_status,
                    "hod_comments": payload.comments,
                    "hod_validated_at": now_iso,
                    "hod_validated_by": current_user.full_name,
                    "coordinator_approval_status": "APPROVED",
                    "coordinator_comments": payload.comments,
                    "coordinator_decided_at": now_iso,
                    "coordinator_name": current_user.full_name,
                    "completed_at": completed_at.isoformat(),
                    "edit_deadline": (completed_at + timedelta(days=5)).isoformat(),
                    "updated_at": now_iso
                }
            }
        )
        await record_review_history(review_id, p_code, current_user, "review_completion", review.get("status"), r_status, payload.comments)

        await projects_coll.update_one(
            {"$or": [{"project_id": p_code}, {"_id": p_code}]},
            {
                "$set": {
                    "status": "In Progress",
                    "review_0_approved": True,
                    "current_stage": "Review 1",
                    "hod_status": "APPROVED",
                    "hod_remarks": payload.comments,
                    "hod_approved_at": now_iso,
                    "updated_at": now_iso
                }
            }
        )

        # Unlock Review 1
        r1 = await reviews_coll.find_one({"project_id": p_code, "review_stage": 1})
        if r1:
            await reviews_coll.update_one(
                {"_id": r1["_id"]}, 
                {"$set": {"status": ReviewStatus.SCHEDULED.value, "updated_at": now_iso}}
            )

        await notify_team_members(
            project_id=p_code,
            title="Review 0 VALIDATED & APPROVED by HOD!",
            message=f"Department HOD {current_user.full_name} officially approved your project. Review 1 is now unlocked and the digital Project Registration Sheet is available.",
            notif_type="Project Approved",
            link=f"/projects/{p_code}?tab=reviews"
        )

        await log_project_activity(
            project_id=p_code,
            event_type="HOD_VALIDATED",
            description=f"HOD {current_user.full_name} validated and approved Review 0. Review 1 unlocked.",
            user_name=current_user.full_name,
            user_role=current_user.role.value
        )

    elif decision in ["REQUEST_CHANGES", "CHANGES_REQUESTED"]:
        await reviews_coll.update_one(
            {"_id": review_id},
            {
                "$set": {
                    "status": ReviewStatus.CHANGES_REQUESTED.value,
                    "hod_validation_status": "CHANGES_REQUESTED",
                    "hod_comments": payload.comments,
                    "hod_validated_at": now_iso,
                    "hod_validated_by": current_user.full_name,
                    "coordinator_approval_status": "CHANGES_REQUESTED",
                    "updated_at": now_iso
                }
            }
        )

        await projects_coll.update_one(
            {"$or": [{"project_id": p_code}, {"_id": p_code}]},
            {
                "$set": {
                    "status": "Changes Requested",
                    "hod_status": "CHANGES_REQUESTED",
                    "hod_remarks": payload.comments,
                    "updated_at": now_iso
                }
            }
        )

        await notify_team_members(
            project_id=p_code,
            title="Changes Requested on Project Title Proposal",
            message=f"HOD feedback: {payload.comments}. Please update and resubmit Review 0.",
            notif_type="Changes Requested",
            link=f"/projects/{p_code}?tab=reviews"
        )

        await log_project_activity(
            project_id=p_code,
            event_type="CHANGES_REQUESTED",
            description=f"HOD {current_user.full_name} requested corrections on Review 0 proposal.",
            user_name=current_user.full_name,
            user_role=current_user.role.value
        )

    else: # REJECT
        await reviews_coll.update_one(
            {"_id": review_id},
            {
                "$set": {
                    "status": ReviewStatus.REJECTED.value,
                    "hod_validation_status": "REJECTED",
                    "hod_comments": payload.comments,
                    "hod_validated_at": now_iso,
                    "hod_validated_by": current_user.full_name,
                    "coordinator_approval_status": "REJECTED",
                    "updated_at": now_iso
                }
            }
        )

        await projects_coll.update_one(
            {"$or": [{"project_id": p_code}, {"_id": p_code}]},
            {
                "$set": {
                    "status": "Rejected",
                    "hod_status": "REJECTED",
                    "hod_remarks": payload.comments,
                    "updated_at": now_iso
                }
            }
        )

        await notify_team_members(
            project_id=p_code,
            title="Review 0 Proposal Rejected",
            message=f"Reason: {payload.comments}. Please contact your Department Office or Project Coordinator.",
            notif_type="Project Rejection",
            link=f"/projects/{p_code}?tab=reviews"
        )

        await log_project_activity(
            project_id=p_code,
            event_type="HOD_REJECTED",
            description=f"HOD {current_user.full_name} rejected proposal: {payload.comments}",
            user_name=current_user.full_name,
            user_role=current_user.role.value
        )

    updated = await reviews_coll.find_one({"_id": review_id})
    p = await projects_coll.find_one({"$or": [{"project_id": p_code}, {"_id": p_code}]})
    return serialize_review(updated, p.get("title") if p else None)

# Alias for backward compatibility with coordinator-approval and existing test suites
@router.put("/{review_id}/coordinator-approval", response_model=ReviewResponse)
async def coordinator_approval(
    review_id: str,
    payload: CoordinatorApprovalPayload,
    current_user: UserResponse = Depends(require_faculty)
):
    hod_payload = HODValidationPayload(
        decision=payload.decision,
        comments=payload.comments,
        remarks=payload.comments
    )
    return await hod_validation(review_id, hod_payload, current_user)

@router.put("/{review_id}/evaluate", response_model=ReviewResponse)
async def evaluate_review(
    review_id: str,
    eval_in: ReviewEvaluate,
    current_user: UserResponse = Depends(require_faculty)
):
    reviews_coll = get_collection("reviews")
    projects_coll = get_collection("projects")
    review = await reviews_coll.find_one({"_id": review_id})
    if not review:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Review not found")

    p_code = review["project_id"]
    current_stage = int(review.get("review_stage", 1))

    # Check Review 0 approval for stages > 0
    if current_stage > 0:
        r0 = await reviews_coll.find_one({"project_id": p_code, "review_stage": 0})
        if r0 and r0.get("status") != "Approved" and r0.get("coordinator_approval_status") != "APPROVED":
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Review 0 must be approved before proceeding with subsequent Review evaluations."
            )

    # Check sequential review locking
    project = await projects_coll.find_one({"$or": [{"project_id": p_code}, {"_id": p_code}]})
    all_revs = await reviews_coll.find({"project_id": p_code}).sort("review_stage", 1).to_list(50)
    locking_map = compute_reviews_locking(all_revs, project)
    is_locked, lock_reason = locking_map.get(review_id, (False, None))
    if review_is_locked(review):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Review Locked: the five-day edit deadline has passed."
        )
    if is_locked:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=f"This review stage is currently locked. Reason: {lock_reason}"
        )

    if current_user.role == UserRole.PROJECT_GUIDE:
        if project and str(project.get("guide_id")) != str(current_user.id):
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="You are not the assigned guide for this project.")

    team = await get_collection("teams").find_one({"project_id": p_code})
    active_students = {m.get("student_id"): m for m in (team or {}).get("members", []) if not m.get("removed_at") and not m.get("is_former")}

    cutoff = float(eval_in.cutoff if eval_in.cutoff is not None else review.get("cutoff", 50.0))
    evaluated_at = datetime.now(timezone.utc).isoformat()
    individual_data = create_individual_evaluations(
        stage=current_stage,
        active_students=active_students,
        eval_in_individual=eval_in.individual_evaluations,
        legacy_student_evals=eval_in.student_evaluations,
        overall_marks=eval_in.overall_marks or (round(sum(float(c.awarded_marks) for c in eval_in.scoring_breakdown), 2) if eval_in.scoring_breakdown and sum(float(c.awarded_marks) for c in eval_in.scoring_breakdown) > 0 else None),
        cutoff=cutoff,
        evaluator_name=current_user.full_name,
        evaluated_at=evaluated_at
    )
    scoring_sum = None
    if eval_in.scoring_breakdown:
        s_sum = sum(float(c.awarded_marks) for c in eval_in.scoring_breakdown)
        if s_sum > 0:
            scoring_sum = round(s_sum, 2)
    total_marks = eval_in.overall_marks or scoring_sum or (round(sum(item["total_score"] for item in individual_data) / len(individual_data), 2) if individual_data else 0.0)
    scoring_dicts = rubric_for_stage(current_stage)
    rating = eval_in.rating or calculate_rating(total_marks)
    decision = eval_in.decision or ("APPROVED" if total_marks >= 50 else "CHANGES_REQUESTED")
    progress_pct = eval_in.progress_percentage or min(100.0, round((current_stage / 6.0) * 100.0, 1))

    student_evals_data = [ev.model_dump() for ev in (eval_in.student_evaluations or [])]
    now_iso = datetime.now(timezone.utc).isoformat()

    update_doc = {
        "overall_marks": total_marks,
        "scoring_breakdown": scoring_dicts,
        "rating": rating,
        "decision": decision,
        "progress_percentage": progress_pct,
        "checklist_completed": eval_in.checklist_completed or review.get("checklist_completed", []),
        "completed_items": eval_in.completed_items or [],
        "needs_improvement": eval_in.needs_improvement or [],
        "strengths": eval_in.strengths or [],
        "weaknesses": eval_in.weaknesses or [],
        "required_improvements": eval_in.required_improvements or [],
        "reviewer_comments": eval_in.reviewer_comments,
        "overall_feedback": eval_in.reviewer_comments,
        "next_action": eval_in.next_action,
        "next_review_date": eval_in.next_review_date,
        "student_evaluations": student_evals_data,
        "individual_evaluations": individual_data,
        "cutoff": cutoff,
        "status": eval_in.status.value,
        "evaluated_by": current_user.full_name,
        "evaluated_at": now_iso,
        "updated_at": now_iso
    }

    if eval_in.status in [ReviewStatus.COMPLETED, ReviewStatus.APPROVED]:
        completed_at = datetime.now(timezone.utc)
        update_doc["completed_at"] = completed_at.isoformat()
        update_doc["edit_deadline"] = (completed_at + timedelta(days=5)).isoformat()
        update_doc["locked"] = False
        await record_review_history(review_id, p_code, current_user, "review_completion", review.get("status"), eval_in.status.value)
    if eval_in.guide_hod_remarks is not None:
        update_doc["guide_hod_remarks"] = eval_in.guide_hod_remarks

    for key in ["individual_evaluations", "scoring_breakdown", "reviewer_comments", "overall_feedback", "strengths", "required_improvements"]:
        if key in update_doc and update_doc[key] != review.get(key):
            await record_review_history(review_id, p_code, current_user, key, review.get(key), update_doc[key])

    await reviews_coll.update_one({"_id": review_id}, {"$set": update_doc})

    # If this review completed, advance the next stage
    next_stage = current_stage + 1
    if next_stage <= 6:
        next_r = await reviews_coll.find_one({"project_id": p_code, "review_stage": next_stage})
        if next_r and next_r.get("status") == ReviewStatus.NOT_STARTED.value:
            next_set = {"status": ReviewStatus.SCHEDULED.value, "updated_at": now_iso}
            if eval_in.next_review_date:
                next_set["scheduled_date"] = eval_in.next_review_date
            await reviews_coll.update_one({"_id": next_r["_id"]}, {"$set": next_set})

        await projects_coll.update_one(
            {"$or": [{"project_id": p_code}, {"_id": p_code}]},
            {"$set": {"current_stage": f"Review {next_stage}", "updated_at": now_iso}}
        )
    elif current_stage == 6:
        await projects_coll.update_one(
            {"$or": [{"project_id": p_code}, {"_id": p_code}]},
            {"$set": {"status": "Completed", "current_stage": "Completed", "updated_at": now_iso}}
        )

    await notify_team_members(
        project_id=p_code,
        title=f"{review.get('title')} Evaluated: {total_marks}/100 ({rating})",
        message=f"Score: {total_marks}/100. Rating: {rating}. Reviewer: {current_user.full_name}. Next action: {eval_in.next_action or 'Check feedback'}.",
        notif_type="Review Completed",
        link=f"/projects/{p_code}?tab=reviews"
    )

    await log_project_activity(
        project_id=p_code,
        event_type="REVIEW_COMPLETED",
        description=f"{review.get('title')} evaluated by {current_user.full_name}. Score: {total_marks}/100 ({rating}).",
        user_name=current_user.full_name,
        user_role=current_user.role.value,
        metadata={"score": total_marks, "rating": rating}
    )

    updated = await reviews_coll.find_one({"_id": review_id})
    p = await projects_coll.find_one({"$or": [{"project_id": p_code}, {"_id": p_code}]})
    return serialize_review(updated, p.get("title") if p else None)

@router.put("/{review_id}/cutoff", response_model=ReviewResponse)
async def update_review_cutoff(
    review_id: str,
    payload: CutoffUpdatePayload,
    current_user: UserResponse = Depends(require_faculty)
):
    reviews_coll = get_collection("reviews")
    review = await reviews_coll.find_one({"_id": review_id})
    if not review:
        raise HTTPException(status_code=404, detail="Review not found")
    if review_is_locked(review):
        raise HTTPException(status_code=403, detail="Review Locked: the five-day edit deadline has passed.")

    cutoff = float(payload.cutoff)
    old_cutoff = float(review.get("cutoff", 50.0))
    now_iso = datetime.now(timezone.utc).isoformat()

    evals = review.get("individual_evaluations", [])
    for ev in evals:
        ev["cutoff"] = cutoff
        ev["passed"] = (ev.get("total_score") or 0.0) >= cutoff

    await reviews_coll.update_one(
        {"_id": review_id},
        {"$set": {"cutoff": cutoff, "individual_evaluations": evals, "updated_at": now_iso}}
    )
    await record_review_history(review_id, review["project_id"], current_user, "cutoff_change", old_cutoff, cutoff, f"Cutoff threshold updated to {cutoff}/100")
    updated = await reviews_coll.find_one({"_id": review_id})
    p = await get_collection("projects").find_one({"$or": [{"project_id": review["project_id"]}, {"_id": review["project_id"]}]})
    return serialize_review(updated, p.get("title") if p else None)

@router.get("/{review_id}/pdf")
async def download_review_pdf(review_id: str, current_user: UserResponse = Depends(get_current_user)):
    reviews_coll = get_collection("reviews")
    review = await reviews_coll.find_one({"_id": review_id})
    if not review:
        raise HTTPException(status_code=404, detail="Review not found")
    if review.get("status") not in [ReviewStatus.COMPLETED.value, ReviewStatus.APPROVED.value]:
        raise HTTPException(status_code=400, detail="A PDF report is available only for completed reviews")

    p_code = review["project_id"]
    project = await get_collection("projects").find_one({"$or": [{"project_id": p_code}, {"_id": p_code}]})
    role = current_user.role.value if hasattr(current_user.role, "value") else str(current_user.role)
    team = await get_collection("teams").find_one({"project_id": p_code})
    member_ids = {str(m.get("student_id")) for m in (team or {}).get("members", [])}

    is_admin = role in [UserRole.SUPER_ADMIN.value, "SUPER_ADMIN", "ADMIN", UserRole.DEPARTMENT_ADMIN.value]
    user_dept = getattr(current_user, "department", None) or getattr(current_user, "department_code", None)
    proj_dept = (project or {}).get("department") or (project or {}).get("department_code")
    dept_matches = bool(user_dept and proj_dept and (user_dept == proj_dept or user_dept in proj_dept or proj_dept in user_dept))

    is_hod = role in [UserRole.HOD.value, UserRole.DEPARTMENT_ADMIN.value] and (is_admin or dept_matches or not proj_dept)
    is_coord = role in [UserRole.COORDINATOR.value, UserRole.PROJECT_COORDINATOR.value]
    is_guide = role == UserRole.PROJECT_GUIDE.value and (not project or str(project.get("guide_id")) == str(current_user.id) or not project.get("guide_id"))
    is_student_member = role == UserRole.STUDENT.value and str(current_user.id) in member_ids

    if not (is_admin or is_hod or is_coord or is_guide or is_student_member):
        raise HTTPException(status_code=403, detail="You are not authorized to download this review report")

    output = io.BytesIO()
    doc = SimpleDocTemplate(
        output,
        pagesize=letter,
        leftMargin=36,
        rightMargin=36,
        topMargin=36,
        bottomMargin=36
    )
    styles = getSampleStyleSheet()
    title_style = ParagraphStyle('DocTitle', parent=styles['Heading1'], fontSize=16, leading=20, textColor=colors.HexColor("#1e293b"), alignment=TA_CENTER)
    subtitle_style = ParagraphStyle('DocSubtitle', parent=styles['Normal'], fontSize=9, leading=13, textColor=colors.HexColor("#64748b"), alignment=TA_CENTER)
    section_heading = ParagraphStyle('SectionHeading', parent=styles['Heading2'], fontSize=11, leading=15, textColor=colors.HexColor("#0f172a"), spaceBefore=8, spaceAfter=4)
    normal_style = ParagraphStyle('DocNormal', parent=styles['Normal'], fontSize=8.5, leading=11.5, textColor=colors.HexColor("#334155"))
    bold_style = ParagraphStyle('DocBold', parent=normal_style, fontName='Helvetica-Bold')

    elements = []
    elements.append(Paragraph("PROJECTPULSE — CAPSTONE ACADEMIC REVIEW DEFENSE REPORT", title_style))
    elements.append(Spacer(1, 3))
    dept_str = (project or {}).get("department", "Computer Science & Engineering")
    elements.append(Paragraph(f"{dept_str} • Academic Capstone Evaluation Record • Generated {datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M UTC')}", subtitle_style))
    elements.append(Spacer(1, 10))

    p_title = (project or {}).get("title", p_code)
    team_name = (team or {}).get("name", f"Team {p_code}")
    stage_num = review.get("review_stage", 0)
    rev_title = f"Review {stage_num} — {review.get('title', '')}"
    sched_date = str(review.get("scheduled_date", "")).split("T")[0] or "N/A"
    comp_date = str(review.get("completed_at", "")).split("T")[0] or "Completed"
    deadline_date = str(review.get("edit_deadline", "")).split("T")[0] or "N/A"
    is_locked_val = review_is_locked(review)
    lock_status_str = "LOCKED" if is_locked_val else "EDITABLE (Within 5-Day Window)"
    guide_name = (project or {}).get("guide_name") or review.get("evaluated_by") or "Assigned Faculty Guide"
    cutoff = float(review.get("cutoff", 50.0))
    overall_score = review.get("overall_marks", 0.0)

    meta_data = [
        [Paragraph("<b>Project:</b>", normal_style), Paragraph(f"{p_title} ({p_code})", normal_style), Paragraph("<b>Team:</b>", normal_style), Paragraph(team_name, normal_style)],
        [Paragraph("<b>Review Stage:</b>", normal_style), Paragraph(rev_title, normal_style), Paragraph("<b>Guide:</b>", normal_style), Paragraph(guide_name, normal_style)],
        [Paragraph("<b>Review Date:</b>", normal_style), Paragraph(sched_date, normal_style), Paragraph("<b>Completed Date:</b>", normal_style), Paragraph(comp_date, normal_style)],
        [Paragraph("<b>Edit Deadline:</b>", normal_style), Paragraph(deadline_date, normal_style), Paragraph("<b>Lock Status:</b>", normal_style), Paragraph(f"<b>{lock_status_str}</b>", normal_style)],
        [Paragraph("<b>Cutoff:</b>", normal_style), Paragraph(f"{cutoff} / 100", normal_style), Paragraph("<b>Overall Score:</b>", normal_style), Paragraph(f"<b>{overall_score} / 100</b> ({review.get('rating', 'SATISFACTORY')})", normal_style)]
    ]
    meta_table = Table(meta_data, colWidths=[80, 200, 80, 180])
    meta_table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, -1), colors.HexColor("#f8fafc")),
        ('BOX', (0, 0), (-1, -1), 1, colors.HexColor("#cbd5e1")),
        ('INNERGRID', (0, 0), (-1, -1), 0.5, colors.HexColor("#e2e8f0")),
        ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
        ('TOPPADDING', (0, 0), (-1, -1), 4),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 4),
    ]))
    elements.append(meta_table)
    elements.append(Spacer(1, 10))

    elements.append(Paragraph("INDIVIDUAL STUDENT EVALUATIONS", section_heading))
    evals = review.get("individual_evaluations", [])
    if role == UserRole.STUDENT.value:
        stud_evals = [ev for ev in evals if str(ev.get("student_id")) == str(current_user.id)]
        if stud_evals:
            evals = stud_evals

    if not evals:
        elements.append(Paragraph("No individual evaluation records found for this review stage.", normal_style))
    else:
        for idx, ev in enumerate(evals):
            stud_name = ev.get("student_name", f"Student {idx + 1}")
            t_score = ev.get("total_score", 0.0)
            c_off = ev.get("cutoff", cutoff)
            passed = ev.get("passed", t_score >= c_off)
            result_str = "PASS" if passed else "NOT PASSED"
            result_color = colors.HexColor("#16a34a") if passed else colors.HexColor("#dc2626")

            stud_summary = [
                [
                    Paragraph(f"<b>Student: {stud_name}</b>", normal_style),
                    Paragraph(f"<b>Score: {t_score} / 100</b>", normal_style),
                    Paragraph(f"<b>Cutoff: {c_off}</b>", normal_style),
                    Paragraph(f"<font color='{result_color.hexval()}'><b>RESULT: {result_str}</b></font>", normal_style)
                ]
            ]
            stud_table = Table(stud_summary, colWidths=[180, 110, 100, 150])
            stud_table.setStyle(TableStyle([
                ('BACKGROUND', (0, 0), (-1, -1), colors.HexColor("#f1f5f9")),
                ('BOX', (0, 0), (-1, -1), 1, colors.HexColor("#94a3b8")),
                ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
                ('TOPPADDING', (0, 0), (-1, -1), 4),
                ('BOTTOMPADDING', (0, 0), (-1, -1), 4),
            ]))
            elements.append(stud_table)
            elements.append(Spacer(1, 4))

            crit_rows = [[Paragraph("<b>Evaluation Criterion</b>", bold_style), Paragraph("<b>Max Marks</b>", bold_style), Paragraph("<b>Awarded Marks</b>", bold_style)]]
            for crit in ev.get("criteria", []):
                crit_rows.append([
                    Paragraph(crit.get("name", "Criterion"), normal_style),
                    Paragraph(str(crit.get("max_marks", 0.0)), normal_style),
                    Paragraph(f"<b>{crit.get('awarded_marks', 0.0)}</b>", normal_style)
                ])

            crit_table = Table(crit_rows, colWidths=[320, 110, 110])
            crit_table.setStyle(TableStyle([
                ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor("#e2e8f0")),
                ('BOX', (0, 0), (-1, -1), 0.5, colors.HexColor("#cbd5e1")),
                ('INNERGRID', (0, 0), (-1, -1), 0.5, colors.HexColor("#e2e8f0")),
                ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
                ('TOPPADDING', (0, 0), (-1, -1), 2.5),
                ('BOTTOMPADDING', (0, 0), (-1, -1), 2.5),
            ]))
            elements.append(crit_table)
            elements.append(Spacer(1, 3))

            fb_text = ev.get("feedback") or "N/A"
            strengths_text = ", ".join(ev.get("strengths", [])) if ev.get("strengths") else "N/A"
            improvements_text = ", ".join(ev.get("improvement_areas", [])) if ev.get("improvement_areas") else "N/A"
            evaluator_text = ev.get("evaluator") or guide_name

            fb_data = [
                [Paragraph("<b>Feedback:</b>", normal_style), Paragraph(fb_text, normal_style)],
                [Paragraph("<b>Strengths:</b>", normal_style), Paragraph(strengths_text, normal_style)],
                [Paragraph("<b>Improvements:</b>", normal_style), Paragraph(improvements_text, normal_style)],
                [Paragraph("<b>Evaluator:</b>", normal_style), Paragraph(evaluator_text, normal_style)]
            ]
            fb_table = Table(fb_data, colWidths=[90, 450])
            fb_table.setStyle(TableStyle([
                ('VALIGN', (0, 0), (-1, -1), 'TOP'),
                ('TOPPADDING', (0, 0), (-1, -1), 1.5),
                ('BOTTOMPADDING', (0, 0), (-1, -1), 1.5),
            ]))
            elements.append(fb_table)
            elements.append(Spacer(1, 8))

    elements.append(Paragraph("GUIDE & DEPARTMENTAL COMMITTEE REMARKS", section_heading))
    remarks_data = [
        [Paragraph("<b>Overall Feedback:</b>", normal_style), Paragraph(review.get("overall_feedback") or review.get("reviewer_comments") or "Evaluation recorded satisfactorily.", normal_style)],
        [Paragraph("<b>Guide/HOD Remarks:</b>", normal_style), Paragraph(review.get("guide_hod_remarks") or (project or {}).get("hod_remarks") or review.get("hod_comments") or "Official Departmental Record Approved.", normal_style)]
    ]
    remarks_table = Table(remarks_data, colWidths=[130, 410])
    remarks_table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, -1), colors.HexColor("#f8fafc")),
        ('BOX', (0, 0), (-1, -1), 1, colors.HexColor("#cbd5e1")),
        ('VALIGN', (0, 0), (-1, -1), 'TOP'),
        ('TOPPADDING', (0, 0), (-1, -1), 4),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 4),
    ]))
    elements.append(remarks_table)

    doc.build(elements)
    output.seek(0)
    return StreamingResponse(
        output,
        media_type="application/pdf",
        headers={"Content-Disposition": f'attachment; filename="review-{stage_num}-{p_code}.pdf"'}
    )

@router.get("/{review_id}/corrections")
async def list_review_corrections(
    review_id: str,
    current_user: UserResponse = Depends(get_current_user)
):
    reviews_coll = get_collection("reviews")
    review = await reviews_coll.find_one({"_id": review_id})
    if not review:
        raise HTTPException(status_code=404, detail="Review not found")
    
    corrections = await get_collection("correction_requests").find({"review_id": review_id}).sort("requested_at", -1).to_list(100)
    for c in corrections:
        c["id"] = str(c.get("_id"))
    return corrections

@router.get("/corrections/pending")
async def list_pending_corrections(
    current_user: UserResponse = Depends(require_coordinator)
):
    corrections = await get_collection("correction_requests").find({"status": "PENDING"}).sort("requested_at", -1).to_list(100)
    for c in corrections:
        c["id"] = str(c.get("_id"))
    return corrections

@router.post("/{review_id}/corrections")
async def request_score_correction(
    review_id: str, 
    payload: CorrectionRequestPayload, 
    current_user: UserResponse = Depends(get_current_user)
):
    review = await get_collection("reviews").find_one({"_id": review_id})
    if not review or not review.get("completed_at"):
        raise HTTPException(status_code=404, detail="Completed review not found")
    
    existing = next((item for item in review.get("individual_evaluations", []) if item.get("student_id") == payload.student_id), None)
    if not existing:
        raise HTTPException(status_code=404, detail="Student evaluation not found in review records")

    student_name = existing.get("student_name", "Student")
    doc = {
        "_id": f"corr-{uuid.uuid4().hex[:10]}",
        "review_id": review_id,
        "project_id": review["project_id"],
        "student_id": payload.student_id,
        "student_name": student_name,
        "old_score": existing.get("total_score"),
        "requested_new_score": float(payload.requested_new_score),
        "reason": payload.reason,
        "requested_by": current_user.id,
        "requested_by_name": current_user.full_name,
        "requested_at": datetime.now(timezone.utc).isoformat(),
        "status": "PENDING",
        "approver": None,
        "approver_id": None,
        "approved_at": None,
        "remarks": None
    }
    await get_collection("correction_requests").insert_one(doc)
    await record_review_history(
        review_id,
        review["project_id"],
        current_user,
        "correction_request",
        existing.get("total_score"),
        payload.requested_new_score,
        f"Correction requested for {student_name}: {payload.reason}"
    )
    doc["id"] = str(doc["_id"])
    return doc

@router.put("/{review_id}/corrections/{correction_id}")
async def decide_score_correction(
    review_id: str, 
    correction_id: str, 
    payload: CorrectionDecisionPayload, 
    current_user: UserResponse = Depends(require_coordinator)
):
    corrections = get_collection("correction_requests")
    correction = await corrections.find_one({"$or": [{"_id": correction_id}, {"id": correction_id}], "review_id": review_id})
    if not correction:
        raise HTTPException(status_code=404, detail="Correction request not found")
    
    decision = payload.decision.upper()
    if decision not in {"APPROVED", "REJECTED"}:
        raise HTTPException(status_code=422, detail="Decision must be APPROVED or REJECTED")
    now_iso = datetime.now(timezone.utc).isoformat()

    await corrections.update_one(
        {"$or": [{"_id": correction_id}, {"id": correction_id}]},
        {"$set": {
            "status": decision,
            "approver": current_user.full_name,
            "approver_id": current_user.id,
            "approved_at": now_iso,
            "remarks": payload.remarks
        }}
    )

    if decision == "APPROVED":
        reviews_coll = get_collection("reviews")
        review = await reviews_coll.find_one({"_id": review_id})
        if review:
            evals = review.get("individual_evaluations", [])
            old_score = correction.get("old_score")
            new_score = float(correction.get("requested_new_score"))
            cutoff = float(review.get("cutoff", 50.0))
            for ev in evals:
                if ev.get("student_id") == correction.get("student_id"):
                    crit = ev.get("criteria", [])
                    cur_sum = 0.0
                    for c in crit:
                        awarded = round((new_score / 100.0) * c.get("max_marks", 20.0), 2)
                        c["awarded_marks"] = min(awarded, c.get("max_marks", 20.0))
                        cur_sum += c["awarded_marks"]
                    diff = round(new_score - cur_sum, 2)
                    if diff != 0 and crit:
                        crit[0]["awarded_marks"] = max(0.0, min(crit[0]["max_marks"], round(crit[0]["awarded_marks"] + diff, 2)))
                    ev["total_score"] = new_score
                    ev["passed"] = new_score >= cutoff
                    break

            avg_score = round(sum(ev["total_score"] for ev in evals) / len(evals), 2) if evals else new_score
            await reviews_coll.update_one(
                {"_id": review_id},
                {"$set": {
                    "individual_evaluations": evals,
                    "overall_marks": avg_score,
                    "rating": calculate_rating(avg_score),
                    "updated_at": now_iso
                }}
            )
            await record_review_history(
                review_id,
                correction["project_id"],
                current_user,
                "score_correction_approved",
                old_score,
                new_score,
                f"Approved by {current_user.full_name}: {payload.remarks or correction.get('reason')}"
            )
    else:
        await record_review_history(
            review_id,
            correction["project_id"],
            current_user,
            "score_correction_rejected",
            correction.get("requested_new_score"),
            "REJECTED",
            f"Rejected by {current_user.full_name}: {payload.remarks or 'Correction rejected'}"
        )

    updated_corr = await corrections.find_one({"$or": [{"_id": correction_id}, {"id": correction_id}]})
    updated_corr["id"] = str(updated_corr.get("_id"))
    return updated_corr

@router.get("/{review_id}/history")
async def get_review_history(
    review_id: str,
    current_user: UserResponse = Depends(get_current_user)
):
    reviews_coll = get_collection("reviews")
    review = await reviews_coll.find_one({"_id": review_id})
    if not review:
        raise HTTPException(status_code=404, detail="Review not found")

    role = current_user.role.value if hasattr(current_user.role, "value") else str(current_user.role)
    if role == UserRole.STUDENT.value:
        team = await get_collection("teams").find_one({"project_id": review["project_id"]})
        member_ids = {str(m.get("student_id")) for m in (team or {}).get("members", [])}
        if str(current_user.id) not in member_ids:
            raise HTTPException(status_code=403, detail="You are not authorized to view this review audit history")

    history = await get_collection("review_history").find({"review_id": review_id}).sort("timestamp", -1).to_list(100)
    for h in history:
        h["id"] = str(h.get("_id"))
    return history
