import uuid
from datetime import datetime, timezone
from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, status, Query
from app.db.mongodb import get_collection
from app.auth.dependencies import get_current_user
from app.schemas.user import UserResponse
from app.schemas.task import TaskResponse, TaskCreate, TaskUpdate, TaskStatus, TaskPriority

router = APIRouter(prefix="/tasks", tags=["Tasks"])

@router.get("/project/{project_id}", response_model=List[TaskResponse])
async def get_project_tasks(
    project_id: str,
    milestone_id: Optional[str] = None,
    assigned_student_id: Optional[str] = None,
    status_filter: Optional[str] = Query(None, alias="status"),
    current_user: UserResponse = Depends(get_current_user)
):
    tasks_coll = get_collection("tasks")
    milestones_coll = get_collection("milestones")
    
    query = {"project_id": project_id}
    if milestone_id:
        query["milestone_id"] = milestone_id
    if assigned_student_id:
        query["assigned_student_id"] = assigned_student_id
    if status_filter:
        query["status"] = status_filter
        
    cursor = tasks_coll.find(query).sort("due_date", 1)
    tasks = await cursor.to_list(200)
    
    # Milestone map
    milestones = await milestones_coll.find({"project_id": project_id}).to_list(100)
    m_map = {str(m.get("_id")): m.get("title") for m in milestones}
    
    results = []
    for t in tasks:
        results.append(TaskResponse(
            id=str(t.get("_id")),
            project_id=t["project_id"],
            milestone_id=t.get("milestone_id"),
            title=t["title"],
            description=t.get("description", ""),
            assigned_student_id=t.get("assigned_student_id"),
            assigned_student_name=t.get("assigned_student_name"),
            priority=t.get("priority", TaskPriority.MEDIUM),
            due_date=t.get("due_date", ""),
            status=t.get("status", TaskStatus.TODO),
            completion_date=t.get("completion_date"),
            created_at=str(t.get("created_at", "")),
            updated_at=t.get("updated_at"),
            milestone_title=m_map.get(str(t.get("milestone_id")))
        ))
    return results

@router.post("/", response_model=TaskResponse, status_code=status.HTTP_201_CREATED)
async def create_task(
    task_in: TaskCreate,
    current_user: UserResponse = Depends(get_current_user)
):
    tasks_coll = get_collection("tasks")
    users_coll = get_collection("users")
    milestones_coll = get_collection("milestones")
    
    assigned_name = None
    if task_in.assigned_student_id:
        user = await users_coll.find_one({"$or": [{"_id": task_in.assigned_student_id}, {"id": task_in.assigned_student_id}]})
        if user:
            assigned_name = user.get("full_name")
            
    m_title = None
    if task_in.milestone_id:
        m = await milestones_coll.find_one({"_id": task_in.milestone_id})
        if m:
            m_title = m.get("title")

    new_id = f"task-{uuid.uuid4().hex[:8]}"
    doc = {
        "_id": new_id,
        "project_id": task_in.project_id,
        "milestone_id": task_in.milestone_id,
        "title": task_in.title.strip(),
        "description": task_in.description.strip(),
        "assigned_student_id": task_in.assigned_student_id,
        "assigned_student_name": assigned_name,
        "priority": task_in.priority.value if hasattr(task_in.priority, "value") else str(task_in.priority),
        "due_date": task_in.due_date,
        "status": TaskStatus.TODO.value,
        "completion_date": None,
        "created_at": datetime.now(timezone.utc).isoformat()
    }
    await tasks_coll.insert_one(doc)
    
    return TaskResponse(
        id=new_id,
        project_id=doc["project_id"],
        milestone_id=doc["milestone_id"],
        title=doc["title"],
        description=doc["description"],
        assigned_student_id=doc["assigned_student_id"],
        assigned_student_name=doc["assigned_student_name"],
        priority=TaskPriority(doc["priority"]),
        due_date=doc["due_date"],
        status=TaskStatus.TODO,
        completion_date=None,
        created_at=doc["created_at"],
        milestone_title=m_title
    )

@router.put("/{task_id}", response_model=TaskResponse)
async def update_task(
    task_id: str,
    update_in: TaskUpdate,
    current_user: UserResponse = Depends(get_current_user)
):
    tasks_coll = get_collection("tasks")
    users_coll = get_collection("users")
    milestones_coll = get_collection("milestones")
    
    update_data = {k: v for k, v in update_in.model_dump().items() if v is not None}
    
    if "status" in update_data and hasattr(update_data["status"], "value"):
        update_data["status"] = update_data["status"].value
        if update_data["status"] == TaskStatus.COMPLETED.value and "completion_date" not in update_data:
            update_data["completion_date"] = datetime.now(timezone.utc).isoformat()
            
    if "priority" in update_data and hasattr(update_data["priority"], "value"):
        update_data["priority"] = update_data["priority"].value
        
    if "assigned_student_id" in update_data and update_data["assigned_student_id"]:
        user = await users_coll.find_one({"$or": [{"_id": update_data["assigned_student_id"]}, {"id": update_data["assigned_student_id"]}]})
        if user:
            update_data["assigned_student_name"] = user.get("full_name")

    update_data["updated_at"] = datetime.now(timezone.utc).isoformat()
    res = await tasks_coll.update_one({"_id": task_id}, {"$set": update_data})
    if res.matched_count == 0:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Task not found")
        
    t = await tasks_coll.find_one({"_id": task_id})
    m_title = None
    if t.get("milestone_id"):
        m = await milestones_coll.find_one({"_id": t["milestone_id"]})
        if m:
            m_title = m.get("title")

    # If milestone_id exists, recalculate milestone completion percentage based on tasks
    if t.get("milestone_id"):
        m_id = t["milestone_id"]
        total_m_tasks = await tasks_coll.count_documents({"milestone_id": m_id})
        done_m_tasks = await tasks_coll.count_documents({"milestone_id": m_id, "status": "COMPLETED"})
        if total_m_tasks > 0:
            calc_perc = round((done_m_tasks / total_m_tasks) * 100.0, 1)
            await milestones_coll.update_one({"_id": m_id}, {"$set": {"completion_percentage": calc_perc}})

    return TaskResponse(
        id=str(t.get("_id")),
        project_id=t["project_id"],
        milestone_id=t.get("milestone_id"),
        title=t["title"],
        description=t.get("description", ""),
        assigned_student_id=t.get("assigned_student_id"),
        assigned_student_name=t.get("assigned_student_name"),
        priority=TaskPriority(t.get("priority", TaskPriority.MEDIUM)),
        due_date=t.get("due_date", ""),
        status=TaskStatus(t.get("status", TaskStatus.TODO)),
        completion_date=t.get("completion_date"),
        created_at=str(t.get("created_at", "")),
        updated_at=t.get("updated_at"),
        milestone_title=m_title
    )

@router.delete("/{task_id}")
async def delete_task(task_id: str, current_user: UserResponse = Depends(get_current_user)):
    tasks_coll = get_collection("tasks")
    res = await tasks_coll.delete_one({"_id": task_id})
    if res.deleted_count == 0:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Task not found")
    return {"message": "Task deleted successfully"}
