import uuid
from datetime import datetime, timezone
from typing import List, Optional, Dict, Any
from fastapi import APIRouter, Depends, HTTPException, status, Query
from app.db.mongodb import get_collection
from app.auth.dependencies import get_current_user, require_faculty, require_coordinator, require_hod, require_class_advisor
from app.schemas.user import UserResponse, UserRole
from app.schemas.project import ProjectResponse, ProjectCreate, ProjectUpdate, ProjectStatus, RegistrationSheetResponse, GuideChangePayload
from app.schemas.health import HealthCategory
from app.ai.health_engine import health_engine
from app.api.reviews import ensure_project_reviews_exist
from app.utils.activity import log_project_activity, send_notification, notify_team_members

router = APIRouter(prefix="/projects", tags=["Projects"])

async def compute_dynamic_project_metrics(p_code: str, project_doc: dict):
    """
    Computes real dynamic completion percentage and AI health score from active database collections.
    """
    milestones = await get_collection("milestones").find({"project_id": p_code}).to_list(100)
    tasks = await get_collection("tasks").find({"project_id": p_code}).to_list(200)
    submissions = await get_collection("submissions").find({"project_id": p_code}).to_list(100)
    reviews = await get_collection("reviews").find({"project_id": p_code}).to_list(50)
    git_data = await get_collection("git_activity").find_one({"project_id": p_code})

    # 1. Milestone progress
    m_pct = 0.0
    if milestones:
        m_pct = sum(float(m.get("completion_percentage", 0.0)) for m in milestones) / len(milestones)

    # 2. Task progress
    t_pct = 0.0
    if tasks:
        completed_tasks = sum(1 for t in tasks if t.get("status") == "COMPLETED")
        t_pct = (completed_tasks / len(tasks)) * 100.0

    # 3. Review progress (7 stages: Review 0 to Review 6)
    r_pct = 0.0
    completed_reviews = sum(1 for r in reviews if r.get("status") in ["Completed", "Approved"])
    r_pct = min(100.0, (completed_reviews / 7.0) * 100.0)

    # Weighted project completion
    if milestones or tasks or reviews:
        comp_percentage = round((0.40 * m_pct) + (0.40 * r_pct) + (0.20 * t_pct), 1)
    else:
        comp_percentage = 0.0

    feedbacks = []
    for m in milestones:
        if m.get("faculty_score") is not None:
            feedbacks.append({"score": float(m["faculty_score"]), "comment": m.get("faculty_feedback")})

    health_result = health_engine.calculate_health(
        project_id=p_code,
        milestones=milestones,
        tasks=tasks,
        submissions=submissions,
        reviews=reviews,
        git_data=git_data or {},
        feedbacks=feedbacks
    )

    await get_collection("health_scores").update_one(
        {"project_id": p_code},
        {"$set": health_result.model_dump()},
        upsert=True
    )

    return health_result.score, health_result.category.value, comp_percentage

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
    
    query = {}
    
    # Department Data Isolation
    user_role = current_user.role.value if hasattr(current_user.role, 'value') else str(current_user.role)
    user_dept = current_user.department
    user_dept_code = current_user.department_code

    if user_role == "SUPER_ADMIN":
        pass
    elif user_role == "STUDENT":
        team_docs = await teams_coll.find({"members.student_id": current_user.id}).to_list(20)
        proj_ids = [t["project_id"] for t in team_docs]
        query["$or"] = [{"project_id": {"$in": proj_ids}}, {"_id": {"$in": proj_ids}}]
    elif user_role in ["COORDINATOR", "PROJECT_COORDINATOR"]:
        query["$or"] = [{"department": user_dept}, {"department_code": user_dept_code}]
    elif user_role in ["HOD", "DEPARTMENT_ADMIN"]:
        query["$or"] = [{"department": user_dept}, {"department_code": user_dept_code}]
    elif user_role == "CLASS_ADVISOR":
        dept_match = [{"department": user_dept}, {"department_code": user_dept_code}]
        if current_user.section:
            query["$and"] = [{"$or": dept_match}, {"section": current_user.section}]
        else:
            query["$or"] = dept_match
    elif user_role == "PROJECT_GUIDE":
        if guide_id and guide_id != "ALL":
            query["guide_id"] = guide_id
        else:
            query["$or"] = [
                {"guide_id": current_user.id},
                {"guide_id": str(current_user.id)}
            ]

    if status_filter and status_filter != "ALL":
        query["status"] = status_filter
    if academic_year:
        query["academic_year"] = academic_year
    if semester:
        query["semester"] = semester
    if domain and domain != "ALL":
        query["domain"] = domain
    if search:
        s_query = [
            {"title": {"$regex": search, "$options": "i"}},
            {"project_id": {"$regex": search, "$options": "i"}},
            {"domain": {"$regex": search, "$options": "i"}},
            {"guide_name": {"$regex": search, "$options": "i"}}
        ]
        if "$or" in query:
            query["$and"] = [{"$or": query.pop("$or")}, {"$or": s_query}]
        else:
            query["$or"] = s_query

    cursor = projects_coll.find(query).sort("created_at", -1)
    projects = await cursor.to_list(length=300)

    results: List[ProjectResponse] = []
    
    for p in projects:
        p_code = p.get("project_id", p.get("_id"))
        
        team = await teams_coll.find_one({"project_id": p_code})
        members = team.get("members", []) if team else []
        members_count = len(members)
        team_id = str(team.get("_id")) if team else None
        team_name = team.get("name") if team else None
        
        h_score, h_cat, comp_pct = await compute_dynamic_project_metrics(p_code, p)
        
        if health_filter and health_filter != "ALL":
            if not h_cat or h_cat.upper() != health_filter.upper():
                continue

        results.append(ProjectResponse(
            id=str(p.get("_id")),
            project_id=p["project_id"],
            title=p["title"],
            description=p.get("description", ""),
            domain=p["domain"],
            sub_domain=p.get("sub_domain"),
            department=p.get("department", "Computer Science & Engineering"),
            department_code=p.get("department_code", "CSE"),
            academic_year=p.get("academic_year", "2025-2026"),
            semester=p.get("semester", 8),
            year=p.get("year", "IV"),
            section=p.get("section", "A"),
            project_type=p.get("project_type", "Final Year Capstone"),
            repository_url=p.get("repository_url"),
            start_date=p.get("start_date", ""),
            expected_completion_date=p.get("expected_completion_date", ""),
            status=ProjectStatus(p.get("status", "In Progress")),
            guide_id=p.get("guide_id"),
            guide_name=p.get("guide_name"),
            coordinator_id=p.get("coordinator_id"),
            coordinator_name=p.get("coordinator_name"),
            hod_id=p.get("hod_id"),
            hod_name=p.get("hod_name"),
            class_advisor_id=p.get("class_advisor_id"),
            class_advisor_name=p.get("class_advisor_name"),
            class_advisor_acknowledged=p.get("class_advisor_acknowledged", False),
            class_advisor_acknowledged_at=p.get("class_advisor_acknowledged_at"),
            problem_statement=p.get("problem_statement"),
            proposed_solution=p.get("proposed_solution"),
            objectives=p.get("objectives", []),
            technology_stack=p.get("technology_stack", []),
            expected_outcome=p.get("expected_outcome"),
            current_stage=p.get("current_stage", "Review 0"),
            review_0_approved=p.get("review_0_approved", False),
            programming_languages=p.get("programming_languages", []),
            frameworks=p.get("frameworks", []),
            database_system=p.get("database_system"),
            ai_ml_technologies=p.get("ai_ml_technologies", []),
            tools_platforms=p.get("tools_platforms", []),
            hardware_details=p.get("hardware_details"),
            guide_review_status=p.get("guide_review_status"),
            guide_rating=p.get("guide_rating"),
            guide_remarks=p.get("guide_remarks"),
            guide_reviewed_at=p.get("guide_reviewed_at"),
            hod_status=p.get("hod_status"),
            hod_remarks=p.get("hod_remarks"),
            hod_approved_at=p.get("hod_approved_at"),
            created_at=str(p.get("created_at", "")),
            updated_at=p.get("updated_at"),
            team_id=team_id,
            team_name=team_name,
            team_members=members,
            team_members_count=members_count,
            health_score=h_score,
            health_category=h_cat,
            completion_percentage=comp_pct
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
    
    count = await projects_coll.count_documents({})
    p_code = f"PRJ-2026-{str(count + 1).zfill(3)}"
    
    dept_name = project_in.department or current_user.department or "Computer Science & Engineering"
    dept_code = project_in.department_code or current_user.department_code or "CSE"

    guide_name = None
    if project_in.guide_id:
        guide = await users_coll.find_one({"$or": [{"_id": project_in.guide_id}, {"id": project_in.guide_id}]})
        if not guide:
            raise HTTPException(status_code=404, detail="Selected project guide not found")

        # Check guide capacity
        max_cap = int(guide.get("max_guide_capacity", 6))
        curr_assigned = await projects_coll.count_documents({
            "guide_id": str(guide.get("_id") or guide.get("id")),
            "status": {"$nin": ["Completed", "Archived", "Rejected", "REJECTED"]}
        })
        curr_assigned = max(curr_assigned, int(guide.get("current_projects", 0)))
        if curr_assigned >= max_cap:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"FULL – No available project slots. Guide '{guide.get('full_name')}' has reached maximum project capacity ({curr_assigned}/{max_cap} slots filled)."
            )
        guide_name = guide.get("full_name")

    # Automatically determine HOD, Coordinator, and Class Advisor for this department
    coord = await users_coll.find_one({
        "role": {"$in": ["COORDINATOR", "PROJECT_COORDINATOR"]},
        "$or": [{"department": dept_name}, {"department_code": dept_code}]
    })
    coord_id = str(coord.get("_id") or coord.get("id")) if coord else "usr-coord-01"
    coord_name = coord.get("full_name") if coord else "Department Coordinator"

    hod = await users_coll.find_one({
        "role": {"$in": ["HOD", "DEPARTMENT_ADMIN"]},
        "$or": [{"department": dept_name}, {"department_code": dept_code}]
    })
    hod_id = str(hod.get("_id") or hod.get("id")) if hod else "usr-admin-01"
    hod_name = hod.get("full_name") if hod else "Head of Department"

    class_adv = await users_coll.find_one({
        "role": "CLASS_ADVISOR",
        "$or": [{"department": dept_name}, {"department_code": dept_code}]
    })
    adv_id = str(class_adv.get("_id") or class_adv.get("id")) if class_adv else None
    adv_name = class_adv.get("full_name") if class_adv else None

    now_iso = datetime.now(timezone.utc).isoformat()
    init_status = "Title Submitted" if current_user.role == UserRole.STUDENT else "Approved"

    new_project = {
        "_id": p_code.lower(),
        "project_id": p_code,
        "title": project_in.title.strip(),
        "description": project_in.description.strip(),
        "domain": project_in.domain.strip(),
        "sub_domain": project_in.sub_domain,
        "department": dept_name,
        "department_code": dept_code,
        "academic_year": project_in.academic_year,
        "semester": project_in.semester,
        "year": project_in.year or "IV",
        "section": project_in.section or "A",
        "project_type": project_in.project_type,
        "repository_url": project_in.repository_url,
        "start_date": project_in.start_date,
        "expected_completion_date": project_in.expected_completion_date,
        "status": init_status,
        "guide_id": project_in.guide_id,
        "guide_name": guide_name,
        "coordinator_id": coord_id,
        "coordinator_name": coord_name,
        "hod_id": hod_id,
        "hod_name": hod_name,
        "class_advisor_id": adv_id,
        "class_advisor_name": adv_name,
        "class_advisor_acknowledged": False,
        "class_advisor_acknowledged_at": None,
        "problem_statement": project_in.problem_statement or project_in.description,
        "proposed_solution": project_in.proposed_solution,
        "objectives": project_in.objectives or ["Formulate problem statement", "Design architecture", "Develop & test prototype"],
        "technology_stack": project_in.technology_stack or ["Python", "FastAPI", "React", "MongoDB"],
        "programming_languages": project_in.programming_languages or ["Python", "JavaScript"],
        "frameworks": project_in.frameworks or ["FastAPI", "React"],
        "database_system": project_in.database_system or "MongoDB",
        "ai_ml_technologies": project_in.ai_ml_technologies or [],
        "tools_platforms": project_in.tools_platforms or ["Git", "Docker", "VS Code"],
        "hardware_details": project_in.hardware_details,
        "expected_outcome": project_in.expected_outcome,
        "current_stage": "Review 0",
        "review_0_approved": False if current_user.role == UserRole.STUDENT else True,
        "created_at": now_iso
    }
    await projects_coll.insert_one(new_project)

    # Initialize Team
    team_members = []
    if current_user.role == UserRole.STUDENT:
        team_members.append({
            "student_id": current_user.id,
            "student_name": current_user.full_name,
            "student_email": current_user.email,
            "roll_number": current_user.roll_number,
            "role": "Team Leader",
            "joined_at": now_iso
        })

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
                    "joined_at": now_iso
                })

    team_name = project_in.team_name or f"Team {project_in.title[:20]}"
    team_doc = {
        "_id": f"team-{uuid.uuid4().hex[:8]}",
        "project_id": p_code,
        "name": team_name,
        "members": team_members,
        "created_at": now_iso
    }
    await teams_coll.insert_one(team_doc)

    # Auto-initialize 6 Milestones
    default_milestones = [
        ("Milestone 1: Problem Definition & Literature Survey", "Conduct thorough literature review and problem formulation.", "2026-02-15", 1),
        ("Milestone 2: Requirement Analysis & SRS", "Specify software/hardware requirements and design test matrices.", "2026-03-05", 2),
        ("Milestone 3: System Design & Architecture", "Produce high-level system architecture and API specifications.", "2026-03-25", 3),
        ("Milestone 4: Core Implementation", "Implement core algorithm/model components and test harnesses.", "2026-04-15", 4),
        ("Milestone 5: Testing & Security Verification", "Run comprehensive unit/integration test suites and benchmarking.", "2026-05-01", 5),
        ("Milestone 6: Final Presentation & Thesis", "Submit final documentation, code repository and presentation deck.", "2026-05-20", 6)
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
            "created_at": now_iso
        }
        for title, desc, due, idx in default_milestones
    ]
    await get_collection("milestones").insert_many(milestone_docs)

    # Auto-initialize Review 0 through 6 lifecycle
    await ensure_project_reviews_exist(p_code, new_project)

    # Log activity
    await log_project_activity(
        project_id=p_code,
        event_type="PROJECT_CREATED",
        description=f"Project '{project_in.title}' created by {current_user.full_name} in {dept_name}.",
        user_name=current_user.full_name,
        user_role=current_user.role.value
    )

    return ProjectResponse(
        id=str(new_project["_id"]),
        project_id=p_code,
        title=new_project["title"],
        description=new_project["description"],
        domain=new_project["domain"],
        sub_domain=new_project.get("sub_domain"),
        department=new_project["department"],
        department_code=new_project["department_code"],
        academic_year=new_project["academic_year"],
        semester=new_project["semester"],
        year=new_project["year"],
        section=new_project["section"],
        project_type=new_project["project_type"],
        repository_url=new_project["repository_url"],
        start_date=new_project["start_date"],
        expected_completion_date=new_project["expected_completion_date"],
        status=ProjectStatus(new_project["status"]),
        guide_id=new_project["guide_id"],
        guide_name=new_project["guide_name"],
        coordinator_id=new_project["coordinator_id"],
        coordinator_name=new_project["coordinator_name"],
        hod_id=new_project["hod_id"],
        hod_name=new_project["hod_name"],
        class_advisor_id=new_project["class_advisor_id"],
        class_advisor_name=new_project["class_advisor_name"],
        class_advisor_acknowledged=False,
        problem_statement=new_project["problem_statement"],
        proposed_solution=new_project["proposed_solution"],
        objectives=new_project["objectives"],
        technology_stack=new_project["technology_stack"],
        expected_outcome=new_project["expected_outcome"],
        current_stage="Review 0",
        review_0_approved=new_project["review_0_approved"],
        created_at=new_project["created_at"],
        team_id=str(team_doc["_id"]),
        team_name=team_name,
        team_members=team_members,
        team_members_count=len(team_members),
        health_score=75.0,
        health_category=HealthCategory.HEALTHY.value,
        completion_percentage=0.0
    )

@router.get("/{project_id}", response_model=ProjectResponse)
async def get_project(project_id: str, current_user: UserResponse = Depends(get_current_user)):
    projects_coll = get_collection("projects")
    teams_coll = get_collection("teams")
    
    p = await projects_coll.find_one({"$or": [{"project_id": project_id}, {"_id": project_id}, {"_id": project_id.lower()}]})
    if not p:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"Project '{project_id}' not found")
        
    p_code = p.get("project_id", p.get("_id"))
    await ensure_project_reviews_exist(p_code, p)

    team = await teams_coll.find_one({"project_id": p_code})
    members = team.get("members", []) if team else []
    members_count = len(members)
    team_id = str(team.get("_id")) if team else None
    team_name = team.get("name") if team else None
    
    h_score, h_cat, comp_pct = await compute_dynamic_project_metrics(p_code, p)

    return ProjectResponse(
        id=str(p.get("_id")),
        project_id=p["project_id"],
        title=p["title"],
        description=p.get("description", ""),
        domain=p["domain"],
        sub_domain=p.get("sub_domain"),
        department=p.get("department", "Computer Science & Engineering"),
        department_code=p.get("department_code", "CSE"),
        academic_year=p.get("academic_year", "2025-2026"),
        semester=p.get("semester", 8),
        year=p.get("year", "IV"),
        section=p.get("section", "A"),
        project_type=p.get("project_type", "Final Year Capstone"),
        repository_url=p.get("repository_url"),
        start_date=p.get("start_date", ""),
        expected_completion_date=p.get("expected_completion_date", ""),
        status=ProjectStatus(p.get("status", "In Progress")),
        guide_id=p.get("guide_id"),
        guide_name=p.get("guide_name"),
        coordinator_id=p.get("coordinator_id"),
        coordinator_name=p.get("coordinator_name"),
        hod_id=p.get("hod_id"),
        hod_name=p.get("hod_name"),
        class_advisor_id=p.get("class_advisor_id"),
        class_advisor_name=p.get("class_advisor_name"),
        class_advisor_acknowledged=p.get("class_advisor_acknowledged", False),
        class_advisor_acknowledged_at=p.get("class_advisor_acknowledged_at"),
        problem_statement=p.get("problem_statement"),
        proposed_solution=p.get("proposed_solution"),
        objectives=p.get("objectives", []),
        technology_stack=p.get("technology_stack", []),
        expected_outcome=p.get("expected_outcome"),
        current_stage=p.get("current_stage", "Review 0"),
        review_0_approved=p.get("review_0_approved", False),
        programming_languages=p.get("programming_languages", []),
        frameworks=p.get("frameworks", []),
        database_system=p.get("database_system"),
        ai_ml_technologies=p.get("ai_ml_technologies", []),
        tools_platforms=p.get("tools_platforms", []),
        hardware_details=p.get("hardware_details"),
        guide_review_status=p.get("guide_review_status"),
        guide_rating=p.get("guide_rating"),
        guide_remarks=p.get("guide_remarks"),
        guide_reviewed_at=p.get("guide_reviewed_at"),
        hod_status=p.get("hod_status"),
        hod_remarks=p.get("hod_remarks"),
        hod_approved_at=p.get("hod_approved_at"),
        created_at=str(p.get("created_at", "")),
        updated_at=p.get("updated_at"),
        team_id=team_id,
        team_name=team_name,
        team_members=members,
        team_members_count=members_count,
        health_score=h_score,
        health_category=h_cat,
        completion_percentage=comp_pct
    )

@router.get("/{project_id}/registration-sheet", response_model=RegistrationSheetResponse)
async def get_project_registration_sheet(
    project_id: str,
    current_user: UserResponse = Depends(get_current_user)
):
    projects_coll = get_collection("projects")
    teams_coll = get_collection("teams")
    reviews_coll = get_collection("reviews")

    p = await projects_coll.find_one({"$or": [{"project_id": project_id}, {"_id": project_id}, {"_id": project_id.lower()}]})
    if not p:
        raise HTTPException(status_code=404, detail="Project not found")

    p_code = p.get("project_id", project_id)
    team = await teams_coll.find_one({"project_id": p_code})
    r0 = await reviews_coll.find_one({"project_id": p_code, "review_stage": 0})
    
    h_score, h_cat, comp_pct = await compute_dynamic_project_metrics(p_code, p)
    
    members = team.get("members", []) if team else []
    team_members_count = len(members)
    now_iso = datetime.now(timezone.utc).isoformat()

    p_resp = ProjectResponse(
        id=str(p.get("_id")),
        project_id=p["project_id"],
        title=p["title"],
        description=p.get("description", ""),
        domain=p["domain"],
        sub_domain=p.get("sub_domain"),
        department=p.get("department", "Computer Science & Engineering"),
        department_code=p.get("department_code", "CSE"),
        academic_year=p.get("academic_year", "2025-2026"),
        semester=p.get("semester", 8),
        year=p.get("year", "IV"),
        section=p.get("section", "A"),
        project_type=p.get("project_type", "Final Year Capstone"),
        repository_url=p.get("repository_url"),
        start_date=p.get("start_date", ""),
        expected_completion_date=p.get("expected_completion_date", ""),
        status=ProjectStatus(p.get("status", "In Progress")),
        guide_id=p.get("guide_id"),
        guide_name=p.get("guide_name"),
        coordinator_id=p.get("coordinator_id"),
        coordinator_name=p.get("coordinator_name"),
        hod_id=p.get("hod_id"),
        hod_name=p.get("hod_name"),
        class_advisor_id=p.get("class_advisor_id"),
        class_advisor_name=p.get("class_advisor_name"),
        class_advisor_acknowledged=p.get("class_advisor_acknowledged", False),
        class_advisor_acknowledged_at=p.get("class_advisor_acknowledged_at"),
        problem_statement=p.get("problem_statement"),
        proposed_solution=p.get("proposed_solution"),
        objectives=p.get("objectives", []),
        technology_stack=p.get("technology_stack", []),
        expected_outcome=p.get("expected_outcome"),
        current_stage=p.get("current_stage", "Review 0"),
        review_0_approved=p.get("review_0_approved", False),
        programming_languages=p.get("programming_languages", []),
        frameworks=p.get("frameworks", []),
        database_system=p.get("database_system"),
        ai_ml_technologies=p.get("ai_ml_technologies", []),
        tools_platforms=p.get("tools_platforms", []),
        hardware_details=p.get("hardware_details"),
        guide_review_status=p.get("guide_review_status"),
        guide_rating=p.get("guide_rating"),
        guide_remarks=p.get("guide_remarks"),
        guide_reviewed_at=p.get("guide_reviewed_at"),
        hod_status=p.get("hod_status"),
        hod_remarks=p.get("hod_remarks"),
        hod_approved_at=p.get("hod_approved_at"),
        created_at=str(p.get("created_at", "")),
        updated_at=p.get("updated_at"),
        team_id=str(team.get("_id")) if team else None,
        team_name=team.get("name") if team else None,
        team_members=members,
        team_members_count=team_members_count,
        health_score=h_score,
        health_category=h_cat,
        completion_percentage=comp_pct
    )

    return RegistrationSheetResponse(
        project=p_resp,
        team=team,
        department_details={
            "department": p.get("department", "CSE"),
            "department_code": p.get("department_code", "CSE"),
            "academic_year": p.get("academic_year", "2025-2026"),
            "semester": p.get("semester", 8),
            "year": p.get("year", "IV"),
            "section": p.get("section", "A"),
            "hod_name": p.get("hod_name"),
            "coordinator_name": p.get("coordinator_name"),
            "class_advisor_name": p.get("class_advisor_name")
        },
        review_0_details=r0,
        generated_at=now_iso
    )

@router.put("/{project_id}/registration-sheet", response_model=RegistrationSheetResponse)
async def update_project_registration_sheet(
    project_id: str,
    payload: Dict[str, Any],
    current_user: UserResponse = Depends(get_current_user)
):
    projects_coll = get_collection("projects")
    p = await projects_coll.find_one({"$or": [{"project_id": project_id}, {"_id": project_id}, {"_id": project_id.lower()}]})
    if not p:
        raise HTTPException(status_code=404, detail="Project not found")

    allowed_fields = [
        "title", "problem_statement", "proposed_solution", "objectives", "sub_domain",
        "programming_languages", "frameworks", "database_system", "ai_ml_technologies",
        "tools_platforms", "hardware_details", "technology_stack"
    ]
    updates = {k: v for k, v in payload.items() if k in allowed_fields}
    updates["updated_at"] = datetime.now(timezone.utc).isoformat()
    await projects_coll.update_one({"$or": [{"project_id": project_id}, {"_id": project_id}]}, {"$set": updates})

    return await get_project_registration_sheet(project_id, current_user)

@router.put("/{project_id}/acknowledge", response_model=ProjectResponse)
async def acknowledge_project_by_class_advisor(
    project_id: str,
    current_user: UserResponse = Depends(get_current_user)
):
    projects_coll = get_collection("projects")
    now_iso = datetime.now(timezone.utc).isoformat()
    await projects_coll.update_one(
        {"$or": [{"project_id": project_id}, {"_id": project_id}, {"_id": project_id.lower()}]},
        {
            "$set": {
                "class_advisor_id": current_user.id,
                "class_advisor_name": current_user.full_name,
                "class_advisor_acknowledged": True,
                "class_advisor_acknowledged_at": now_iso,
                "updated_at": now_iso
            }
        }
    )
    await log_project_activity(
        project_id=project_id,
        event_type="CLASS_ADVISOR_ACKNOWLEDGED",
        description=f"Class Advisor {current_user.full_name} acknowledged and verified student project status.",
        user_name=current_user.full_name,
        user_role=current_user.role.value
    )
    return await get_project(project_id, current_user)

@router.put("/{project_id}", response_model=ProjectResponse)
async def update_project(
    project_id: str,
    project_update: ProjectUpdate,
    current_user: UserResponse = Depends(get_current_user)
):
    projects_coll = get_collection("projects")
    p = await projects_coll.find_one({"$or": [{"project_id": project_id}, {"_id": project_id}, {"_id": project_id.lower()}]})
    if not p:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Project not found")

    p_code = p.get("project_id", project_id)
    update_data = {k: v for k, v in project_update.model_dump().items() if v is not None}
    
    if current_user.role == UserRole.STUDENT:
        forbidden_fields = ["guide_id", "coordinator_id", "status", "academic_year", "semester"]
        for f in forbidden_fields:
            if f in update_data:
                del update_data[f]

    # If guide assignment changed, enforce capacity
    if "guide_id" in update_data and update_data["guide_id"]:
        if current_user.role not in [UserRole.COORDINATOR, UserRole.PROJECT_COORDINATOR, UserRole.HOD, UserRole.DEPARTMENT_ADMIN, UserRole.SUPER_ADMIN]:
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Only coordinator, HOD, or admin can replace a project guide")
        previous_guide = {"guide_id": p.get("guide_id"), "guide_name": p.get("guide_name")}
        guide = await get_collection("users").find_one({"$or": [{"_id": update_data["guide_id"]}, {"id": update_data["guide_id"]}]})
        if guide:
            max_cap = int(guide.get("max_guide_capacity", 6))
            curr_assigned = await projects_coll.count_documents({
                "guide_id": str(guide.get("_id") or guide.get("id")),
                "status": {"$nin": ["Completed", "Archived", "Rejected", "REJECTED"]}
            })
            if curr_assigned >= max_cap:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail=f"FULL – No available project slots. Guide '{guide.get('full_name')}' has reached maximum project capacity ({curr_assigned}/{max_cap} slots filled)."
                )
            update_data["guide_name"] = guide.get("full_name")
            await send_notification(
                recipient_id=str(guide.get("_id") or guide.get("id")),
                title="Assigned as Project Guide",
                message=f"You have been assigned as Faculty Guide for project {p_code}: '{p.get('title')}'.",
                notif_type="Guide Assignment",
                project_id=p_code
            )
            await log_project_activity(
                project_id=p_code,
                event_type="GUIDE_ASSIGNED",
                description=f"Faculty Guide assigned: {guide.get('full_name')} by {current_user.full_name}.",
                user_name=current_user.full_name,
                user_role=current_user.role.value
            )
            await get_collection("guide_assignments").insert_one({
                "project_id": p_code,
                "previous_guide": previous_guide,
                "new_guide": {"guide_id": update_data["guide_id"], "guide_name": guide.get("full_name")},
                "changed_by": current_user.id,
                "changed_by_name": current_user.full_name,
                "changed_at": now_iso if "now_iso" in locals() else datetime.now(timezone.utc).isoformat(),
                "reason": project_update.guide_change_reason if hasattr(project_update, "guide_change_reason") else None,
            })

    if "status" in update_data and hasattr(update_data["status"], "value"):
        update_data["status"] = update_data["status"].value

    now_iso = datetime.now(timezone.utc).isoformat()
    update_data["updated_at"] = now_iso

    await projects_coll.update_one({"$or": [{"project_id": project_id}, {"_id": project_id}]}, {"$set": update_data})
    
    await log_project_activity(
        project_id=p_code,
        event_type="PROJECT_UPDATED",
        description=f"Project details updated by {current_user.full_name}.",
        user_name=current_user.full_name,
        user_role=current_user.role.value
    )

    return await get_project(project_id, current_user)

@router.put("/{project_id}/guide", response_model=ProjectResponse)
async def replace_project_guide(
    project_id: str,
    payload: GuideChangePayload,
    current_user: UserResponse = Depends(require_coordinator)
):
    projects_coll = get_collection("projects")
    p = await projects_coll.find_one({"$or": [{"project_id": project_id}, {"_id": project_id}, {"_id": project_id.lower()}]})
    if not p:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Project not found")

    p_code = p.get("project_id", project_id)
    new_guide_id = payload.new_guide_id
    guide = await get_collection("users").find_one({"$or": [{"_id": new_guide_id}, {"id": new_guide_id}]})
    if not guide:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="New faculty guide user not found")

    max_cap = int(guide.get("max_guide_capacity", 6))
    curr_assigned = await projects_coll.count_documents({
        "guide_id": str(guide.get("_id") or guide.get("id")),
        "status": {"$nin": ["Completed", "Archived", "Rejected", "REJECTED"]}
    })
    if curr_assigned >= max_cap:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"FULL – No available project slots. Guide '{guide.get('full_name')}' has reached maximum project capacity ({curr_assigned}/{max_cap} slots filled)."
        )

    now_iso = datetime.now(timezone.utc).isoformat()
    previous_guide = {"guide_id": p.get("guide_id"), "guide_name": p.get("guide_name")}
    new_guide_info = {"guide_id": str(guide.get("_id") or guide.get("id")), "guide_name": guide.get("full_name")}

    await projects_coll.update_one(
        {"$or": [{"project_id": project_id}, {"_id": project_id}]},
        {"$set": {
            "guide_id": new_guide_info["guide_id"],
            "guide_name": new_guide_info["guide_name"],
            "updated_at": now_iso
        }}
    )

    await get_collection("guide_assignments").insert_one({
        "project_id": p_code,
        "previous_guide": previous_guide,
        "new_guide": new_guide_info,
        "changed_by": current_user.id,
        "changed_by_name": current_user.full_name,
        "changed_at": now_iso,
        "reason": payload.reason
    })

    await send_notification(
        recipient_id=new_guide_info["guide_id"],
        title="Assigned as Project Guide",
        message=f"You have been assigned as Faculty Guide for project {p_code}: '{p.get('title')}'. Reason: {payload.reason}.",
        notif_type="Guide Assignment",
        project_id=p_code
    )

    await log_project_activity(
        project_id=p_code,
        event_type="GUIDE_REPLACED",
        description=f"Faculty Guide changed from {previous_guide.get('guide_name')} to {new_guide_info['guide_name']} by {current_user.full_name}. Reason: {payload.reason}",
        user_name=current_user.full_name,
        user_role=current_user.role.value
    )

    return await get_project(project_id, current_user)

@router.get("/{project_id}/guide-history")
async def get_guide_history(
    project_id: str,
    current_user: UserResponse = Depends(get_current_user)
):
    p = await get_collection("projects").find_one({"$or": [{"project_id": project_id}, {"_id": project_id}]})
    p_code = p.get("project_id", project_id) if p else project_id
    history = await get_collection("guide_assignments").find({"project_id": p_code}).sort("changed_at", -1).to_list(100)
    for h in history:
        h["id"] = str(h.get("_id"))
        h["_id"] = str(h.get("_id"))
    return history

@router.get("/{project_id}/timeline")
async def get_project_timeline(project_id: str, current_user: UserResponse = Depends(get_current_user)):
    p = await get_collection("projects").find_one({"$or": [{"project_id": project_id}, {"_id": project_id}]})
    p_code = p.get("project_id", project_id) if p else project_id

    cursor = get_collection("audit_logs").find({"project_id": p_code}).sort("timestamp", -1).limit(100)
    logs = await cursor.to_list(100)
    
    return [
        {
            "id": str(l.get("_id")),
            "event_type": l.get("event_type", "ACTIVITY"),
            "description": l.get("description", ""),
            "user_name": l.get("user_name", "System"),
            "user_role": l.get("user_role", "SYSTEM"),
            "timestamp": l.get("timestamp", ""),
            "metadata": l.get("metadata", {})
        }
        for l in logs
    ]

@router.delete("/{project_id}")
async def delete_project(project_id: str, current_user: UserResponse = Depends(require_coordinator)):
    projects_coll = get_collection("projects")
    res = await projects_coll.delete_one({"$or": [{"project_id": project_id}, {"_id": project_id}]})
    if res.deleted_count == 0:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Project not found")
    return {"message": f"Project {project_id} deleted successfully"}
