import uuid
from datetime import datetime, timezone
from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, status
from app.db.mongodb import get_collection
from app.auth.dependencies import get_current_user
from app.schemas.user import UserResponse
from app.schemas.milestone import MilestoneResponse, MilestoneCreate, MilestoneUpdate, MilestoneStatus

router = APIRouter(prefix="/milestones", tags=["Milestones"])

@router.get("/project/{project_id}", response_model=List[MilestoneResponse])
async def get_project_milestones(project_id: str, current_user: UserResponse = Depends(get_current_user)):
    milestones_coll = get_collection("milestones")
    tasks_coll = get_collection("tasks")
    
    cursor = milestones_coll.find({"project_id": project_id}).sort("order_index", 1)
    milestones = await cursor.to_list(100)
    
    results = []
    for m in milestones:
        m_id = str(m.get("_id"))
        task_count = await tasks_coll.count_documents({"milestone_id": m_id})
        completed_count = await tasks_coll.count_documents({"milestone_id": m_id, "status": "COMPLETED"})
        
        results.append(MilestoneResponse(
            id=m_id,
            project_id=m["project_id"],
            title=m["title"],
            description=m.get("description", ""),
            start_date=m.get("start_date", ""),
            due_date=m.get("due_date", ""),
            order_index=m.get("order_index", 1),
            completion_percentage=m.get("completion_percentage", 0.0),
            status=m.get("status", MilestoneStatus.NOT_STARTED),
            submission_requirement=m.get("submission_requirement", "Deliverables"),
            submission_status=m.get("submission_status", "Pending"),
            faculty_feedback=m.get("faculty_feedback"),
            faculty_score=m.get("faculty_score"),
            created_at=str(m.get("created_at", "")),
            updated_at=m.get("updated_at"),
            task_count=task_count,
            completed_task_count=completed_count
        ))
    return results

@router.post("/", response_model=MilestoneResponse, status_code=status.HTTP_201_CREATED)
async def create_milestone(
    milestone_in: MilestoneCreate,
    current_user: UserResponse = Depends(get_current_user)
):
    milestones_coll = get_collection("milestones")
    m_id = f"ms-{uuid.uuid4().hex[:8]}"
    
    doc = {
        "_id": m_id,
        "project_id": milestone_in.project_id,
        "title": milestone_in.title.strip(),
        "description": milestone_in.description.strip(),
        "start_date": milestone_in.start_date,
        "due_date": milestone_in.due_date,
        "order_index": milestone_in.order_index or 1,
        "completion_percentage": 0.0,
        "status": MilestoneStatus.NOT_STARTED.value,
        "submission_requirement": milestone_in.submission_requirement or "Deliverable submission",
        "submission_status": "Pending",
        "faculty_feedback": None,
        "faculty_score": None,
        "created_at": datetime.now(timezone.utc).isoformat()
    }
    await milestones_coll.insert_one(doc)
    
    return MilestoneResponse(
        id=m_id,
        project_id=doc["project_id"],
        title=doc["title"],
        description=doc["description"],
        start_date=doc["start_date"],
        due_date=doc["due_date"],
        order_index=doc["order_index"],
        completion_percentage=0.0,
        status=MilestoneStatus.NOT_STARTED,
        submission_requirement=doc["submission_requirement"],
        submission_status=doc["submission_status"],
        created_at=doc["created_at"],
        task_count=0,
        completed_task_count=0
    )

@router.put("/{milestone_id}", response_model=MilestoneResponse)
async def update_milestone(
    milestone_id: str,
    update_in: MilestoneUpdate,
    current_user: UserResponse = Depends(get_current_user)
):
    milestones_coll = get_collection("milestones")
    tasks_coll = get_collection("tasks")
    
    update_data = {k: v for k, v in update_in.model_dump().items() if v is not None}
    if "status" in update_data and hasattr(update_data["status"], "value"):
        update_data["status"] = update_data["status"].value
        
    update_data["updated_at"] = datetime.now(timezone.utc).isoformat()
    res = await milestones_coll.update_one({"_id": milestone_id}, {"$set": update_data})
    if res.matched_count == 0:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Milestone not found")
        
    m = await milestones_coll.find_one({"_id": milestone_id})
    task_count = await tasks_coll.count_documents({"milestone_id": milestone_id})
    completed_count = await tasks_coll.count_documents({"milestone_id": milestone_id, "status": "COMPLETED"})
    
    return MilestoneResponse(
        id=str(m.get("_id")),
        project_id=m["project_id"],
        title=m["title"],
        description=m.get("description", ""),
        start_date=m.get("start_date", ""),
        due_date=m.get("due_date", ""),
        order_index=m.get("order_index", 1),
        completion_percentage=m.get("completion_percentage", 0.0),
        status=m.get("status", MilestoneStatus.NOT_STARTED),
        submission_requirement=m.get("submission_requirement", "Deliverables"),
        submission_status=m.get("submission_status", "Pending"),
        faculty_feedback=m.get("faculty_feedback"),
        faculty_score=m.get("faculty_score"),
        created_at=str(m.get("created_at", "")),
        updated_at=m.get("updated_at"),
        task_count=task_count,
        completed_task_count=completed_count
    )

@router.delete("/{milestone_id}")
async def delete_milestone(milestone_id: str, current_user: UserResponse = Depends(get_current_user)):
    milestones_coll = get_collection("milestones")
    res = await milestones_coll.delete_one({"_id": milestone_id})
    if res.deleted_count == 0:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Milestone not found")
    return {"message": "Milestone deleted successfully"}
