import uuid
from datetime import datetime, timezone
from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, status, Query
from app.db.mongodb import get_collection
from app.auth.dependencies import get_current_user, require_faculty
from app.schemas.user import UserResponse
from app.schemas.review import ReviewResponse, ReviewCreate, ReviewEvaluate, ReviewStatus, ReviewType

router = APIRouter(prefix="/reviews", tags=["Reviews"])

@router.get("/", response_model=List[ReviewResponse])
async def list_all_reviews(
    project_id: Optional[str] = None,
    review_status: Optional[str] = Query(None, alias="status"),
    current_user: UserResponse = Depends(get_current_user)
):
    reviews_coll = get_collection("reviews")
    projects_coll = get_collection("projects")
    
    query = {}
    if project_id:
        query["project_id"] = project_id
    if review_status:
        query["status"] = review_status
        
    cursor = reviews_coll.find(query).sort("scheduled_date", 1)
    reviews = await cursor.to_list(150)
    
    # Cache projects for titles
    projects = await projects_coll.find({}).to_list(200)
    p_map = {p.get("project_id", p.get("_id")): p.get("title") for p in projects}

    results = []
    for r in reviews:
        results.append(ReviewResponse(
            id=str(r.get("_id")),
            project_id=r["project_id"],
            review_type=ReviewType(r["review_type"]),
            title=r["title"],
            scheduled_date=r["scheduled_date"],
            venue=r.get("venue", "Seminar Hall 2"),
            panel_members=r.get("panel_members", []),
            evaluation_criteria=r.get("evaluation_criteria", []),
            status=ReviewStatus(r.get("status", ReviewStatus.SCHEDULED)),
            max_marks=r.get("max_marks", 100.0),
            overall_marks=r.get("overall_marks"),
            overall_feedback=r.get("overall_feedback"),
            student_evaluations=r.get("student_evaluations", []),
            created_at=str(r.get("created_at", "")),
            project_title=p_map.get(r["project_id"]),
            project_code=r["project_id"]
        ))
    return results

@router.get("/project/{project_id}", response_model=List[ReviewResponse])
async def get_project_reviews(project_id: str, current_user: UserResponse = Depends(get_current_user)):
    return await list_all_reviews(project_id=project_id, review_status=None, current_user=current_user)

@router.post("/", response_model=ReviewResponse, status_code=status.HTTP_201_CREATED)
async def schedule_review(
    review_in: ReviewCreate,
    current_user: UserResponse = Depends(require_faculty)
):
    reviews_coll = get_collection("reviews")
    projects_coll = get_collection("projects")
    teams_coll = get_collection("teams")
    
    project = await projects_coll.find_one({"$or": [{"project_id": review_in.project_id}, {"_id": review_in.project_id}]})
    if not project:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Project not found")

    new_id = f"rev-{uuid.uuid4().hex[:8]}"
    criteria = review_in.evaluation_criteria or [
        "Problem Definition & Novelty",
        "System Architecture & Methodology",
        "Implementation Quality & Live Demo",
        "Team Presentation & Technical Q&A"
    ]

    doc = {
        "_id": new_id,
        "project_id": review_in.project_id,
        "review_type": review_in.review_type.value,
        "title": review_in.title.strip(),
        "scheduled_date": review_in.scheduled_date,
        "venue": review_in.venue or "Seminar Hall 2 / Online Evaluation",
        "panel_members": review_in.panel_members or [current_user.full_name],
        "evaluation_criteria": criteria,
        "status": ReviewStatus.SCHEDULED.value,
        "max_marks": review_in.max_marks or 100.0,
        "overall_marks": None,
        "overall_feedback": None,
        "student_evaluations": [],
        "created_at": datetime.now(timezone.utc).isoformat()
    }
    await reviews_coll.insert_one(doc)

    # Notify team members
    team = await teams_coll.find_one({"project_id": review_in.project_id})
    if team:
        for member in team.get("members", []):
            await get_collection("notifications").insert_one({
                "_id": f"notif-{uuid.uuid4().hex[:8]}",
                "recipient_id": member["student_id"],
                "title": f"New Review Scheduled: {review_in.review_type.value}",
                "message": f"Review scheduled on {review_in.scheduled_date} at {doc['venue']}.",
                "notification_type": "Review Scheduled",
                "project_id": review_in.project_id,
                "link": f"/projects/{review_in.project_id}?tab=reviews",
                "is_read": False,
                "created_at": datetime.now(timezone.utc).isoformat()
            })

    return ReviewResponse(
        id=new_id,
        project_id=doc["project_id"],
        review_type=ReviewType(doc["review_type"]),
        title=doc["title"],
        scheduled_date=doc["scheduled_date"],
        venue=doc["venue"],
        panel_members=doc["panel_members"],
        evaluation_criteria=doc["evaluation_criteria"],
        status=ReviewStatus.SCHEDULED,
        max_marks=doc["max_marks"],
        overall_marks=None,
        overall_feedback=None,
        student_evaluations=[],
        created_at=doc["created_at"],
        project_title=project.get("title"),
        project_code=review_in.project_id
    )

@router.put("/{review_id}/evaluate", response_model=ReviewResponse)
async def evaluate_review(
    review_id: str,
    eval_in: ReviewEvaluate,
    current_user: UserResponse = Depends(require_faculty)
):
    reviews_coll = get_collection("reviews")
    review = await reviews_coll.find_one({"_id": review_id})
    if not review:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Review not found")

    student_evals_data = [ev.model_dump() for ev in eval_in.student_evaluations]
    
    now_dt = datetime.now(timezone.utc).isoformat()
    await reviews_coll.update_one(
        {"_id": review_id},
        {
            "$set": {
                "overall_marks": eval_in.overall_marks,
                "overall_feedback": eval_in.overall_feedback,
                "student_evaluations": student_evals_data,
                "status": eval_in.status.value,
                "evaluated_by": current_user.full_name,
                "evaluated_at": now_dt,
                "updated_at": now_dt
            }
        }
    )

    # Notify students
    for ev in eval_in.student_evaluations:
        await get_collection("notifications").insert_one({
            "_id": f"notif-{uuid.uuid4().hex[:8]}",
            "recipient_id": ev.student_id,
            "title": "Review Evaluation Released",
            "message": f"Marks: {ev.marks}/{review.get('max_marks', 100)}. Feedback: {ev.individual_feedback or eval_in.overall_feedback}",
            "notification_type": "Feedback Received",
            "project_id": review.get("project_id"),
            "link": f"/projects/{review.get('project_id')}?tab=reviews",
            "is_read": False,
            "created_at": now_dt
        })

    updated = await reviews_coll.find_one({"_id": review_id})
    project = await get_collection("projects").find_one({"$or": [{"project_id": updated["project_id"]}, {"_id": updated["project_id"]}]})

    return ReviewResponse(
        id=str(updated.get("_id")),
        project_id=updated["project_id"],
        review_type=ReviewType(updated["review_type"]),
        title=updated["title"],
        scheduled_date=updated["scheduled_date"],
        venue=updated.get("venue", "Seminar Hall 2"),
        panel_members=updated.get("panel_members", []),
        evaluation_criteria=updated.get("evaluation_criteria", []),
        status=ReviewStatus(updated.get("status", ReviewStatus.COMPLETED)),
        max_marks=updated.get("max_marks", 100.0),
        overall_marks=updated.get("overall_marks"),
        overall_feedback=updated.get("overall_feedback"),
        student_evaluations=updated.get("student_evaluations", []),
        created_at=str(updated.get("created_at", "")),
        project_title=project.get("title") if project else None,
        project_code=updated["project_id"]
    )
