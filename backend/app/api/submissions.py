import uuid
from datetime import datetime, timezone
from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, status, UploadFile, File, Form, Query
from fastapi.responses import FileResponse
from app.db.mongodb import get_collection
from app.auth.dependencies import get_current_user, require_faculty
from app.schemas.user import UserResponse
from app.schemas.submission import SubmissionResponse, SubmissionReview, SubmissionStatus
from app.utils.file_storage import file_storage_service
from app.utils.activity import log_project_activity, send_notification

router = APIRouter(prefix="/submissions", tags=["Submissions"])

@router.get("/", response_model=List[SubmissionResponse])
async def list_submissions(
    project_id: Optional[str] = None,
    status_filter: Optional[str] = Query(None, alias="status"),
    current_user: UserResponse = Depends(get_current_user)
):
    subs_coll = get_collection("submissions")
    milestones_coll = get_collection("milestones")
    projects_coll = get_collection("projects")
    teams_coll = get_collection("teams")

    role = current_user.role.value if hasattr(current_user.role, 'value') else str(current_user.role)
    query = {}

    if project_id and project_id != "ALL":
        query["project_id"] = project_id
    else:
        if role == "STUDENT":
            team_docs = await teams_coll.find({"members.student_id": current_user.id}).to_list(20)
            p_ids = [t["project_id"] for t in team_docs]
            query["$or"] = [
                {"project_id": {"$in": p_ids}},
                {"submitted_by": current_user.id}
            ]
        elif role == "PROJECT_GUIDE":
            proj_docs = await projects_coll.find({"guide_id": {"$in": [current_user.id, str(current_user.id)]}}).to_list(100)
            p_ids = [p["project_id"] for p in proj_docs]
            query["project_id"] = {"$in": p_ids}
        elif role in ["COORDINATOR", "PROJECT_COORDINATOR", "HOD", "DEPARTMENT_ADMIN"]:
            dept = current_user.department
            dept_code = current_user.department_code
            proj_docs = await projects_coll.find({"$or": [{"department": dept}, {"department_code": dept_code}]}).to_list(200)
            p_ids = [p["project_id"] for p in proj_docs]
            query["project_id"] = {"$in": p_ids}

    if status_filter and status_filter != "ALL":
        query["status"] = status_filter

    cursor = subs_coll.find(query).sort("submission_date", -1)
    submissions = await cursor.to_list(300)

    milestones = await milestones_coll.find({}).to_list(500)
    m_map = {str(m.get("_id")): m.get("title") for m in milestones}

    results = []
    for s in submissions:
        results.append(SubmissionResponse(
            id=str(s.get("_id")),
            project_id=s["project_id"],
            milestone_id=s["milestone_id"],
            version=s.get("version", 1),
            title=s["title"],
            notes=s.get("notes"),
            file_name=s["file_name"],
            file_size_bytes=s["file_size_bytes"],
            file_type=s["file_type"],
            file_url=s["file_url"],
            submitted_by=s["submitted_by"],
            submitted_by_name=s["submitted_by_name"],
            submission_date=s["submission_date"],
            is_late=s.get("is_late", False),
            late_by_days=s.get("late_by_days", 0),
            timeliness_label=s.get("timeliness_label", "ON TIME"),
            status=s.get("status", SubmissionStatus.SUBMITTED),
            faculty_feedback=s.get("faculty_feedback"),
            faculty_reviewed_by=s.get("faculty_reviewed_by"),
            faculty_reviewed_at=s.get("faculty_reviewed_at"),
            marks_awarded=s.get("marks_awarded"),
            created_at=str(s.get("created_at", "")),
            milestone_title=m_map.get(str(s.get("milestone_id")))
        ))
    return results

@router.get("/project/{project_id}", response_model=List[SubmissionResponse])
async def get_project_submissions(project_id: str, current_user: UserResponse = Depends(get_current_user)):
    subs_coll = get_collection("submissions")
    milestones_coll = get_collection("milestones")
    
    cursor = subs_coll.find({"project_id": project_id}).sort("submission_date", -1)
    submissions = await cursor.to_list(100)
    
    milestones = await milestones_coll.find({"project_id": project_id}).to_list(100)
    m_map = {str(m.get("_id")): m.get("title") for m in milestones}
    
    results = []
    for s in submissions:
        results.append(SubmissionResponse(
            id=str(s.get("_id")),
            project_id=s["project_id"],
            milestone_id=s["milestone_id"],
            version=s.get("version", 1),
            title=s["title"],
            notes=s.get("notes"),
            file_name=s["file_name"],
            file_size_bytes=s["file_size_bytes"],
            file_type=s["file_type"],
            file_url=s["file_url"],
            submitted_by=s["submitted_by"],
            submitted_by_name=s["submitted_by_name"],
            submission_date=s["submission_date"],
            is_late=s.get("is_late", False),
            late_by_days=s.get("late_by_days", 0),
            timeliness_label=s.get("timeliness_label", "ON TIME"),
            status=s.get("status", SubmissionStatus.SUBMITTED),
            faculty_feedback=s.get("faculty_feedback"),
            faculty_reviewed_by=s.get("faculty_reviewed_by"),
            faculty_reviewed_at=s.get("faculty_reviewed_at"),
            marks_awarded=s.get("marks_awarded"),
            created_at=str(s.get("created_at", "")),
            milestone_title=m_map.get(str(s.get("milestone_id")))
        ))
    return results

@router.post("/upload", response_model=SubmissionResponse, status_code=status.HTTP_201_CREATED)
async def upload_submission(
    project_id: str = Form(...),
    milestone_id: str = Form(...),
    title: str = Form(...),
    notes: Optional[str] = Form(None),
    file: UploadFile = File(...),
    current_user: UserResponse = Depends(get_current_user)
):
    subs_coll = get_collection("submissions")
    milestones_coll = get_collection("milestones")
    
    # Check milestone exists
    milestone = await milestones_coll.find_one({"_id": milestone_id})
    if not milestone:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Milestone not found")
        
    # Determine version (v1, v2, etc.)
    previous_count = await subs_coll.count_documents({"project_id": project_id, "milestone_id": milestone_id})
    version_num = previous_count + 1
    
    # Save file to storage
    file_info = await file_storage_service.save_file(file)
    
    # Check timeliness against milestone due date
    now_dt = datetime.now(timezone.utc)
    due_date_str = milestone.get("due_date", "")
    is_late = False
    late_days = 0
    timeliness_label = "ON TIME"
    
    if due_date_str:
        try:
            due_date = datetime.fromisoformat(due_date_str.split("T")[0]).replace(tzinfo=timezone.utc)
            if now_dt.date() > due_date.date():
                is_late = True
                late_days = (now_dt.date() - due_date.date()).days
                timeliness_label = f"LATE BY {late_days} DAY{'S' if late_days > 1 else ''}"
        except Exception:
            pass

    new_id = f"sub-{uuid.uuid4().hex[:8]}"
    doc = {
        "_id": new_id,
        "project_id": project_id,
        "milestone_id": milestone_id,
        "version": version_num,
        "title": title.strip(),
        "notes": notes.strip() if notes else None,
        "file_name": file_info["original_name"],
        "file_size_bytes": file_info["file_size"],
        "file_type": file_info["file_type"],
        "file_url": file_info["relative_url"],
        "stored_name": file_info["stored_name"],
        "submitted_by": current_user.id,
        "submitted_by_name": current_user.full_name,
        "submission_date": now_dt.isoformat(),
        "is_late": is_late,
        "late_by_days": late_days,
        "timeliness_label": timeliness_label,
        "status": SubmissionStatus.SUBMITTED.value,
        "faculty_feedback": None,
        "faculty_reviewed_by": None,
        "faculty_reviewed_at": None,
        "marks_awarded": None,
        "created_at": now_dt.isoformat()
    }
    await subs_coll.insert_one(doc)

    # Update milestone submission_status
    await milestones_coll.update_one(
        {"_id": milestone_id},
        {"$set": {"submission_status": "Submitted", "status": "Submitted", "updated_at": now_dt.isoformat()}}
    )

    # Send Notification to Guide / Coordinator
    project = await get_collection("projects").find_one({"$or": [{"project_id": project_id}, {"_id": project_id}]})
    if project and project.get("guide_id"):
        await get_collection("notifications").insert_one({
            "_id": f"notif-{uuid.uuid4().hex[:8]}",
            "recipient_id": project["guide_id"],
            "title": "Deliverable Submitted",
            "message": f"{current_user.full_name} submitted '{title}' for Milestone: {milestone.get('title')}",
            "notification_type": "Submission Received",
            "project_id": project_id,
            "link": f"/projects/{project_id}?tab=submissions",
            "is_read": False,
            "created_at": now_dt.isoformat()
        })

    await log_project_activity(
        project_id=project_id,
        event_type="SUBMISSION_RECEIVED",
        description=f"Deliverable '{title}' (v{version_num}) uploaded for {milestone.get('title')} by {current_user.full_name}.",
        user_name=current_user.full_name,
        user_role=current_user.role.value
    )

    return SubmissionResponse(
        id=new_id,
        project_id=doc["project_id"],
        milestone_id=doc["milestone_id"],
        version=version_num,
        title=doc["title"],
        notes=doc["notes"],
        file_name=doc["file_name"],
        file_size_bytes=doc["file_size_bytes"],
        file_type=doc["file_type"],
        file_url=doc["file_url"],
        submitted_by=doc["submitted_by"],
        submitted_by_name=doc["submitted_by_name"],
        submission_date=doc["submission_date"],
        is_late=is_late,
        late_by_days=late_days,
        timeliness_label=timeliness_label,
        status=SubmissionStatus.SUBMITTED,
        created_at=doc["created_at"],
        milestone_title=milestone.get("title")
    )

@router.put("/{submission_id}/review", response_model=SubmissionResponse)
@router.put("/{submission_id}/evaluate", response_model=SubmissionResponse)
async def review_submission(
    submission_id: str,
    review_in: SubmissionReview,
    current_user: UserResponse = Depends(require_faculty)
):
    subs_coll = get_collection("submissions")
    milestones_coll = get_collection("milestones")
    
    sub = await subs_coll.find_one({"_id": submission_id})
    if not sub:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Submission not found")
        
    now_dt = datetime.now(timezone.utc).isoformat()
    status_val = review_in.status.value if hasattr(review_in.status, "value") else str(review_in.status)
    
    await subs_coll.update_one(
        {"_id": submission_id},
        {
            "$set": {
                "status": status_val,
                "faculty_feedback": review_in.faculty_feedback,
                "faculty_reviewed_by": current_user.full_name,
                "faculty_reviewed_at": now_dt,
                "marks_awarded": review_in.marks_awarded,
                "updated_at": now_dt
            }
        }
    )
    
    # Update associated milestone status and feedback
    m_status = "Approved" if status_val == "Approved" else ("In Progress" if status_val == "Rejected" else "Under Review")
    await milestones_coll.update_one(
        {"_id": sub["milestone_id"]},
        {
            "$set": {
                "status": m_status,
                "submission_status": status_val,
                "faculty_feedback": review_in.faculty_feedback,
                "faculty_score": review_in.marks_awarded,
                "completion_percentage": 100.0 if status_val == "Approved" else 60.0,
                "updated_at": now_dt
            }
        }
    )

    # Notify student
    await get_collection("notifications").insert_one({
        "_id": f"notif-{uuid.uuid4().hex[:8]}",
        "recipient_id": sub["submitted_by"],
        "title": f"Submission {status_val}",
        "message": f"{current_user.full_name} reviewed your submission for '{sub.get('title')}'. Status: {status_val}.",
        "notification_type": "Submission Reviewed",
        "project_id": sub.get("project_id"),
        "link": f"/projects/{sub.get('project_id')}?tab=submissions",
        "is_read": False,
        "created_at": now_dt
    })

    await log_project_activity(
        project_id=sub.get("project_id"),
        event_type="SUBMISSION_REVIEWED",
        description=f"Faculty {current_user.full_name} evaluated deliverable '{sub.get('title')}': {status_val} (Marks: {review_in.marks_awarded or 'N/A'}).",
        user_name=current_user.full_name,
        user_role=current_user.role.value
    )

    updated = await subs_coll.find_one({"_id": submission_id})
    m = await milestones_coll.find_one({"_id": updated["milestone_id"]})
    
    return SubmissionResponse(
        id=str(updated.get("_id")),
        project_id=updated["project_id"],
        milestone_id=updated["milestone_id"],
        version=updated.get("version", 1),
        title=updated["title"],
        notes=updated.get("notes"),
        file_name=updated["file_name"],
        file_size_bytes=updated["file_size_bytes"],
        file_type=updated["file_type"],
        file_url=updated["file_url"],
        submitted_by=updated["submitted_by"],
        submitted_by_name=updated["submitted_by_name"],
        submission_date=updated["submission_date"],
        is_late=updated.get("is_late", False),
        late_by_days=updated.get("late_by_days", 0),
        timeliness_label=updated.get("timeliness_label", "ON TIME"),
        status=SubmissionStatus(updated.get("status", SubmissionStatus.SUBMITTED)),
        faculty_feedback=updated.get("faculty_feedback"),
        faculty_reviewed_by=updated.get("faculty_reviewed_by"),
        faculty_reviewed_at=updated.get("faculty_reviewed_at"),
        marks_awarded=updated.get("marks_awarded"),
        created_at=str(updated.get("created_at", "")),
        milestone_title=m.get("title") if m else None
    )

@router.get("/files/{stored_name}")
async def download_submission_file(stored_name: str):
    file_path = file_storage_service.get_file_path(stored_name)
    return FileResponse(path=file_path, filename=file_path.name)
