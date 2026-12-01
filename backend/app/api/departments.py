import uuid
from datetime import datetime, timezone
from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, status, Query
from app.db.mongodb import get_collection
from app.auth.dependencies import get_current_user, require_admin
from app.schemas.user import UserResponse, GuideProfileResponse, UserRole
from app.schemas.department import DepartmentResponse, DepartmentCreate, DepartmentUpdate

router = APIRouter(prefix="/departments", tags=["Departments"])

DEFAULT_DEPARTMENTS = [
    {"id": "dept-cse", "department_id": "dept-cse", "name": "Computer Science & Engineering", "code": "CSE", "academic_year": "2025-2026", "is_active": True},
    {"id": "dept-aiml", "department_id": "dept-aiml", "name": "Artificial Intelligence & Machine Learning", "code": "AIML", "academic_year": "2025-2026", "is_active": True},
    {"id": "dept-ece", "department_id": "dept-ece", "name": "Electronics & Communication Engineering", "code": "ECE", "academic_year": "2025-2026", "is_active": True},
    {"id": "dept-aids", "department_id": "dept-aids", "name": "Artificial Intelligence & Data Science", "code": "AI&DS", "academic_year": "2025-2026", "is_active": True},
    {"id": "dept-eee", "department_id": "dept-eee", "name": "Electrical & Electronics Engineering", "code": "EEE", "academic_year": "2025-2026", "is_active": True},
    {"id": "dept-mech", "department_id": "dept-mech", "name": "Mechanical Engineering", "code": "MECH", "academic_year": "2025-2026", "is_active": True},
    {"id": "dept-civil", "department_id": "dept-civil", "name": "Civil Engineering", "code": "CIVIL", "academic_year": "2025-2026", "is_active": True},
]

async def ensure_default_departments():
    coll = get_collection("departments")
    count = await coll.count_documents({})
    if count == 0:
        now = datetime.now(timezone.utc).isoformat()
        for d in DEFAULT_DEPARTMENTS:
            doc = {**d, "_id": d["id"], "created_at": now, "updated_at": now}
            await coll.insert_one(doc)

@router.get("/", response_model=List[DepartmentResponse])
async def list_departments():
    coll = get_collection("departments")
    await ensure_default_departments()
    cursor = coll.find({"is_active": True})
    departments = []
    
    users_coll = get_collection("users")
    projects_coll = get_collection("projects")

    async for d in cursor:
        dept_id = str(d.get("_id") or d.get("id"))
        dept_code = d.get("code")
        dept_name = d.get("name")
        
        # Count projects & students for this department
        p_count = await projects_coll.count_documents({
            "$or": [{"department": dept_name}, {"department_code": dept_code}]
        })
        s_count = await users_coll.count_documents({
            "role": "STUDENT",
            "$or": [{"department": dept_name}, {"department_code": dept_code}]
        })
        f_count = await users_coll.count_documents({
            "role": {"$in": ["PROJECT_GUIDE", "COORDINATOR", "PROJECT_COORDINATOR", "HOD", "DEPARTMENT_ADMIN", "CLASS_ADVISOR"]},
            "$or": [{"department": dept_name}, {"department_code": dept_code}]
        })
        
        departments.append(DepartmentResponse(
            id=dept_id,
            department_id=dept_id,
            name=dept_name,
            code=dept_code,
            hod_id=d.get("hod_id"),
            hod_name=d.get("hod_name"),
            coordinator_ids=d.get("coordinator_ids", []),
            class_advisor_ids=d.get("class_advisor_ids", []),
            academic_year=d.get("academic_year", "2025-2026"),
            is_active=d.get("is_active", True),
            total_projects=p_count,
            total_students=s_count,
            total_faculty=f_count,
            created_at=str(d.get("created_at", "")),
            updated_at=str(d.get("updated_at", ""))
        ))
    return departments

@router.get("/{dept_key}", response_model=DepartmentResponse)
async def get_department(dept_key: str):
    coll = get_collection("departments")
    await ensure_default_departments()
    d = await coll.find_one({
        "$or": [
            {"_id": dept_key},
            {"id": dept_key},
            {"code": dept_key.upper()},
            {"name": {"$regex": f"^{dept_key}$", "$options": "i"}}
        ]
    })
    if not d:
        raise HTTPException(status_code=404, detail="Department not found")
        
    dept_id = str(d.get("_id") or d.get("id"))
    dept_code = d.get("code")
    dept_name = d.get("name")
    
    users_coll = get_collection("users")
    projects_coll = get_collection("projects")
    p_count = await projects_coll.count_documents({"$or": [{"department": dept_name}, {"department_code": dept_code}]})
    s_count = await users_coll.count_documents({"role": "STUDENT", "$or": [{"department": dept_name}, {"department_code": dept_code}]})
    f_count = await users_coll.count_documents({
        "role": {"$in": ["PROJECT_GUIDE", "COORDINATOR", "PROJECT_COORDINATOR", "HOD", "DEPARTMENT_ADMIN", "CLASS_ADVISOR"]},
        "$or": [{"department": dept_name}, {"department_code": dept_code}]
    })

    return DepartmentResponse(
        id=dept_id,
        department_id=dept_id,
        name=dept_name,
        code=dept_code,
        hod_id=d.get("hod_id"),
        hod_name=d.get("hod_name"),
        coordinator_ids=d.get("coordinator_ids", []),
        class_advisor_ids=d.get("class_advisor_ids", []),
        academic_year=d.get("academic_year", "2025-2026"),
        is_active=d.get("is_active", True),
        total_projects=p_count,
        total_students=s_count,
        total_faculty=f_count,
        created_at=str(d.get("created_at", "")),
        updated_at=str(d.get("updated_at", ""))
    )

@router.get("/{dept_key}/guides", response_model=List[GuideProfileResponse])
async def get_department_guides(dept_key: str):
    """
    Returns faculty guides belonging to the requested department with exact project capacity and available slots.
    """
    dept_coll = get_collection("departments")
    await ensure_default_departments()
    dept = await dept_coll.find_one({
        "$or": [
            {"_id": dept_key},
            {"id": dept_key},
            {"code": dept_key.upper()},
            {"name": {"$regex": f"^{dept_key}$", "$options": "i"}}
        ]
    })
    
    users_coll = get_collection("users")
    projects_coll = get_collection("projects")
    
    query = {"role": "PROJECT_GUIDE", "is_active": True}
    if dept:
        query["$or"] = [
            {"department": dept.get("name")},
            {"department_code": dept.get("code")}
        ]
    elif dept_key.upper() in ["CSE", "AIML", "ECE", "AI&DS", "EEE", "MECH", "CIVIL"]:
        query["$or"] = [
            {"department_code": dept_key.upper()},
            {"department": {"$regex": dept_key, "$options": "i"}}
        ]
        
    guides_cursor = users_coll.find(query)
    results = []
    
    async for g in guides_cursor:
        g_id = str(g.get("_id") or g.get("id"))
        max_cap = int(g.get("max_guide_capacity", 6))
        
        # Compute live assigned active projects count
        curr_assigned = await projects_coll.count_documents({
            "guide_id": g_id,
            "status": {"$nin": ["Completed", "Archived", "Rejected", "REJECTED"]}
        })
        curr_assigned = max(curr_assigned, int(g.get("current_projects", 0)))
        
        avail_slots = max(0, max_cap - curr_assigned)
        is_avail = (avail_slots > 0)
        
        results.append(GuideProfileResponse(
            id=g_id,
            full_name=g.get("full_name", "Faculty Guide"),
            email=g.get("email", ""),
            department=g.get("department", "CSE"),
            department_code=g.get("department_code", "CSE"),
            designation=g.get("designation", "Faculty Guide"),
            specialization=g.get("specialization", "Applied Computer Science"),
            max_capacity=max_cap,
            current_projects=curr_assigned,
            available_slots=avail_slots,
            is_available=is_avail
        ))
        
    return results

@router.post("/", response_model=DepartmentResponse, status_code=status.HTTP_201_CREATED)
async def create_department(
    dept_in: DepartmentCreate,
    current_user: UserResponse = Depends(require_admin)
):
    coll = get_collection("departments")
    dept_id = f"dept-{dept_in.code.lower()}"
    existing = await coll.find_one({"$or": [{"_id": dept_id}, {"code": dept_in.code.upper()}]})
    if existing:
        raise HTTPException(status_code=400, detail="Department with this code already exists")
    
    now = datetime.now(timezone.utc).isoformat()
    doc = {
        "_id": dept_id,
        "department_id": dept_id,
        "name": dept_in.name.strip(),
        "code": dept_in.code.upper().strip(),
        "hod_id": dept_in.hod_id,
        "hod_name": dept_in.hod_name,
        "coordinator_ids": dept_in.coordinator_ids,
        "class_advisor_ids": dept_in.class_advisor_ids,
        "academic_year": dept_in.academic_year,
        "is_active": dept_in.is_active,
        "created_at": now,
        "updated_at": now
    }
    await coll.insert_one(doc)
    return DepartmentResponse(
        id=dept_id,
        department_id=dept_id,
        name=doc["name"],
        code=doc["code"],
        hod_id=doc["hod_id"],
        hod_name=doc["hod_name"],
        coordinator_ids=doc["coordinator_ids"],
        class_advisor_ids=doc["class_advisor_ids"],
        academic_year=doc["academic_year"],
        is_active=doc["is_active"],
        total_projects=0,
        total_students=0,
        total_faculty=0,
        created_at=now,
        updated_at=now
    )

@router.put("/{dept_id}", response_model=DepartmentResponse)
async def update_department(
    dept_id: str,
    dept_in: DepartmentUpdate,
    current_user: UserResponse = Depends(require_admin)
):
    coll = get_collection("departments")
    update_data = {k: v for k, v in dept_in.model_dump().items() if v is not None}
    if not update_data:
        raise HTTPException(status_code=400, detail="No fields provided for update")
    update_data["updated_at"] = datetime.now(timezone.utc).isoformat()
    res = await coll.update_one({"$or": [{"_id": dept_id}, {"id": dept_id}, {"code": dept_id.upper()}]}, {"$set": update_data})
    if res.matched_count == 0:
        raise HTTPException(status_code=404, detail="Department not found")
    return await get_department(dept_id)

