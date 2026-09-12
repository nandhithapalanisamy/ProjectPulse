import uuid
from datetime import datetime, timezone
from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, status, Query
from app.db.mongodb import get_collection
from app.auth.dependencies import get_current_user, require_faculty, require_coordinator
from app.schemas.user import UserResponse, UserRole
from app.schemas.project import ProjectResponse, ProjectCreate, ProjectUpdate, ProjectStatus
from app.schemas.health import HealthCategory
from app.ai.health_engine import health_engine

router = APIRouter(prefix="/projects", tags=["Projects"])

@router.get("/", response_model=List[ProjectResponse])
async def list_projects(
    status_filter: Optional[str] = Query(None, alias="status"),
    health_filter: Optional[str] = Query(None, alias="health"),
    guide_id: Optional[str] = None,
    academic_year: Optional[str] = None,
    semester: Optional[int] = None,
    domain: Optional[str] = None,
    search: Optional[str] = None,
    current_user: UserResponse = Depends(get_current_user)
):
    projects_coll = get_collection("projects")
    teams_coll = get_collection("teams")
    health_coll = get_collection("health_scores")
    
    query = {}
    
    # If student, list only their project(s)
    if current_user.role == UserRole.STUDENT:
        team_docs = await teams_coll.find({"members.student_id": current_user.id}).to_list(10)
        proj_ids = [t["project_id"] for t in team_docs]
        query["$or"] = [{"project_id": {"$in": proj_ids}}, {"_id": {"$in": proj_ids}}]
    elif current_user.role == UserRole.PROJECT_GUIDE and not guide_id:
        # If guide, default to their assigned projects unless specified
        # (they can still pass guide_id=all or view all if desired)
        pass

    if status_filter and status_filter != "ALL":
        query["status"] = status_filter
    if guide_id and guide_id != "ALL":
        query["guide_id"] = guide_id
    if academic_year:
        query["academic_year"] = academic_year
    if semester:
        query["semester"] = semester
    if domain and domain != "ALL":
        query["domain"] = domain
    if search:
        query["$or"] = [
            {"title": {"$regex": search, "$options": "i"}},
            {"project_id": {"$regex": search, "$options": "i"}},
            {"domain": {"$regex": search, "$options": "i"}},
            {"guide_name": {"$regex": search, "$options": "i"}}
        ]

    cursor = projects_coll.find(query).sort("created_at", -1)
    projects = await cursor.to_list(length=200)

    results: List[ProjectResponse] = []
    
    for p in projects:
        p_code = p.get("project_id", p.get("_id"))
        
        # Get team info
        team = await teams_coll.find_one({"project_id": p_code})
        members_count = len(team.get("members", [])) if team else 0
        team_id = str(team.get("_id")) if team else None
        
        # Get cached health score
        health = await health_coll.find_one({"project_id": p_code})
        h_score = health.get("score") if health else None
        h_cat = health.get("category") if health else None
        
        # Filter by health status if requested
        if health_filter and health_filter != "ALL":
            if not h_cat or h_cat.upper() != health_filter.upper():
                continue
                
        # Calculate milestone completion percentage
        milestones = await get_collection("milestones").find({"project_id": p_code}).to_list(50)
        avg_completion = 0.0
        if milestones:
            avg_completion = sum(float(m.get("completion_percentage", 0.0)) for m in milestones) / len(milestones)

        results.append(ProjectResponse(
            id=str(p.get("_id")),
            project_id=p["project_id"],
            title=p["title"],
            description=p.get("description", ""),
            domain=p["domain"],
            academic_year=p.get("academic_year", "2025-2026"),
            semester=p.get("semester", 8),
            project_type=p.get("project_type", "Final Year Capstone"),
            repository_url=p.get("repository_url"),
            start_date=p.get("start_date", ""),
            expected_completion_date=p.get("expected_completion_date", ""),
            status=p.get("status", ProjectStatus.PENDING_APPROVAL),
            guide_id=p.get("guide_id"),
            guide_name=p.get("guide_name"),
            coordinator_id=p.get("coordinator_id"),
            coordinator_name=p.get("coordinator_name"),
            created_at=str(p.get("created_at", "")),
            updated_at=p.get("updated_at"),
            team_id=team_id,
            team_members_count=members_count,
            health_score=h_score,
            health_category=h_cat,
            completion_percentage=round(avg_completion, 1)
        ))

    return results

@router.post("/", response_model=ProjectResponse, status_code=status.HTTP_201_CREATED)
async def create_project(
    project_in: ProjectCreate,
    current_user: UserResponse = Depends(get_current_user)
):
    projects_coll = get_collection("projects")
    teams_coll = get_collection("teams")
    users_coll = get_collection("users")
    
    # Generate Project ID like PRJ-2026-00X
    count = await projects_coll.count_documents({})
    p_code = f"PRJ-2026-{str(count + 1).zfill(3)}"
    
    guide_name = None
    if project_in.guide_id:
        guide = await users_coll.find_one({"$or": [{"_id": project_in.guide_id}, {"id": project_in.guide_id}]})
        if guide:
            guide_name = guide.get("full_name")

    new_project = {
        "_id": p_code.lower(),
        "project_id": p_code,
        "title": project_in.title.strip(),
        "description": project_in.description.strip(),
        "domain": project_in.domain.strip(),
        "academic_year": project_in.academic_year,
        "semester": project_in.semester,
        "project_type": project_in.project_type,
        "repository_url": project_in.repository_url,
        "start_date": project_in.start_date,
        "expected_completion_date": project_in.expected_completion_date,
        "status": ProjectStatus.PENDING_APPROVAL.value if current_user.role == UserRole.STUDENT else ProjectStatus.APPROVED.value,
        "guide_id": project_in.guide_id,
        "guide_name": guide_name,
        "coordinator_id": current_user.id if current_user.role == UserRole.COORDINATOR else "usr-coord-01",
        "coordinator_name": current_user.full_name if current_user.role == UserRole.COORDINATOR else "Dr. Rajesh Verma",
        "created_at": datetime.now(timezone.utc).isoformat()
    }
    await projects_coll.insert_one(new_project)

    # Initialize Team
    team_members = []
    # If student created it, add student as Team Leader
    if current_user.role == UserRole.STUDENT:
        team_members.append({
            "student_id": current_user.id,
            "student_name": current_user.full_name,
            "student_email": current_user.email,
            "roll_number": current_user.roll_number,
            "role": "Team Leader",
            "joined_at": datetime.now(timezone.utc).isoformat()
        })

    # Add other specified members
    for s_id in (project_in.member_ids or []):
        if s_id != current_user.id:
            s_user = await users_coll.find_one({"$or": [{"_id": s_id}, {"id": s_id}]})
            if s_user:
                assigned_role = (project_in.initial_roles or {}).get(s_id, "Developer")
                team_members.append({
                    "student_id": str(s_user.get("_id") or s_user.get("id")),
                    "student_name": s_user["full_name"],
                    "student_email": s_user["email"],
                    "roll_number": s_user.get("roll_number"),
                    "role": assigned_role,
                    "joined_at": datetime.now(timezone.utc).isoformat()
                })

    team_doc = {
        "_id": f"team-{uuid.uuid4().hex[:8]}",
        "project_id": p_code,
        "name": f"Team {project_in.title[:20]}",
        "members": team_members,
        "created_at": datetime.now(timezone.utc).isoformat()
    }
    await teams_coll.insert_one(team_doc)

    # Automatically generate standard 6 academic milestones for student project lifecycle
    default_milestones = [
        ("Milestone 1: Problem Definition & Literature Survey", "Conduct thorough literature review and problem formulation.", "2026-01-30", 1),
        ("Milestone 2: Requirement Analysis & SRS", "Specify software/hardware requirements and design test matrices.", "2026-02-20", 2),
        ("Milestone 3: System Design & Architecture", "Produce high-level system architecture and API specifications.", "2026-03-15", 3),
        ("Milestone 4: Core Implementation", "Implement core algorithm/model components and test harnesses.", "2026-04-10", 4),
        ("Milestone 5: Testing & Security Verification", "Run comprehensive unit/integration test suites and benchmarking.", "2026-04-30", 5),
        ("Milestone 6: Final Presentation & Thesis", "Submit final documentation, code repository and presentation deck.", "2026-05-15", 6)
    ]
    milestone_docs = [
        {
            "_id": f"ms-{uuid.uuid4().hex[:8]}",
            "project_id": p_code,
            "title": title,
            "description": desc,
            "start_date": project_in.start_date,
            "due_date": due,
            "order_index": idx,
            "completion_percentage": 0.0,
            "status": "Not Started",
            "submission_requirement": "Technical document and verification evidence",
            "submission_status": "Pending",
            "faculty_feedback": None,
            "faculty_score": None,
            "created_at": datetime.now(timezone.utc).isoformat()
        }
        for title, desc, due, idx in default_milestones
    ]
    await get_collection("milestones").insert_many(milestone_docs)

    return ProjectResponse(
        id=str(new_project["_id"]),
        project_id=p_code,
        title=new_project["title"],
        description=new_project["description"],
        domain=new_project["domain"],
        academic_year=new_project["academic_year"],
        semester=new_project["semester"],
        project_type=new_project["project_type"],
        repository_url=new_project["repository_url"],
        start_date=new_project["start_date"],
        expected_completion_date=new_project["expected_completion_date"],
        status=ProjectStatus(new_project["status"]),
        guide_id=new_project["guide_id"],
        guide_name=new_project["guide_name"],
        coordinator_id=new_project["coordinator_id"],
        coordinator_name=new_project["coordinator_name"],
        created_at=new_project["created_at"],
        team_id=str(team_doc["_id"]),
        team_members_count=len(team_members),
        health_score=75.0,
        health_category=HealthCategory.HEALTHY.value,
        completion_percentage=0.0
    )

@router.get("/{project_id}", response_model=ProjectResponse)
async def get_project(project_id: str, current_user: UserResponse = Depends(get_current_user)):
    projects_coll = get_collection("projects")
    teams_coll = get_collection("teams")
    health_coll = get_collection("health_scores")
    
    p = await projects_coll.find_one({"$or": [{"project_id": project_id}, {"_id": project_id}, {"_id": project_id.lower()}]})
    if not p:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"Project '{project_id}' not found")
        
    p_code = p.get("project_id", p.get("_id"))
    team = await teams_coll.find_one({"project_id": p_code})
    members_count = len(team.get("members", [])) if team else 0
    team_id = str(team.get("_id")) if team else None
    
    health = await health_coll.find_one({"project_id": p_code})
    h_score = health.get("score") if health else None
    h_cat = health.get("category") if health else None
    
    milestones = await get_collection("milestones").find({"project_id": p_code}).to_list(50)
    avg_completion = 0.0
    if milestones:
        avg_completion = sum(float(m.get("completion_percentage", 0.0)) for m in milestones) / len(milestones)

    return ProjectResponse(
        id=str(p.get("_id")),
        project_id=p["project_id"],
        title=p["title"],
        description=p.get("description", ""),
        domain=p["domain"],
        academic_year=p.get("academic_year", "2025-2026"),
        semester=p.get("semester", 8),
        project_type=p.get("project_type", "Final Year Capstone"),
        repository_url=p.get("repository_url"),
        start_date=p.get("start_date", ""),
        expected_completion_date=p.get("expected_completion_date", ""),
        status=p.get("status", ProjectStatus.IN_PROGRESS),
        guide_id=p.get("guide_id"),
        guide_name=p.get("guide_name"),
        coordinator_id=p.get("coordinator_id"),
        coordinator_name=p.get("coordinator_name"),
        created_at=str(p.get("created_at", "")),
        updated_at=p.get("updated_at"),
        team_id=team_id,
        team_members_count=members_count,
        health_score=h_score,
        health_category=h_cat,
        completion_percentage=round(avg_completion, 1)
    )

@router.put("/{project_id}", response_model=ProjectResponse)
async def update_project(
    project_id: str,
    project_update: ProjectUpdate,
    current_user: UserResponse = Depends(get_current_user)
):
    projects_coll = get_collection("projects")
    p = await projects_coll.find_one({"$or": [{"project_id": project_id}, {"_id": project_id}]})
    if not p:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Project not found")
        
    update_data = {k: v for k, v in project_update.model_dump().items() if v is not None}
    
    # If guide_id changed, update guide_name
    if "guide_id" in update_data and update_data["guide_id"]:
        guide = await get_collection("users").find_one({"$or": [{"_id": update_data["guide_id"]}, {"id": update_data["guide_id"]}]})
        if guide:
            update_data["guide_name"] = guide.get("full_name")
            
    if "status" in update_data and hasattr(update_data["status"], "value"):
        update_data["status"] = update_data["status"].value

    update_data["updated_at"] = datetime.now(timezone.utc).isoformat()
    await projects_coll.update_one({"$or": [{"project_id": project_id}, {"_id": project_id}]}, {"$set": update_data})
    
    return await get_project(project_id, current_user)

@router.delete("/{project_id}")
async def delete_project(project_id: str, current_user: UserResponse = Depends(require_coordinator)):
    projects_coll = get_collection("projects")
    res = await projects_coll.delete_one({"$or": [{"project_id": project_id}, {"_id": project_id}]})
    if res.deleted_count == 0:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Project not found")
    return {"message": f"Project {project_id} deleted successfully"}
