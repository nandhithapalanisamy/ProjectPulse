import uuid
from datetime import datetime, timezone
from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, status, Query
from app.db.mongodb import get_collection
from app.auth.jwt import get_password_hash
from app.auth.dependencies import get_current_user, require_faculty, require_admin
from app.schemas.user import UserResponse, UserCreate, UserUpdate, UserRole

router = APIRouter(prefix="/users", tags=["Users"])

@router.get("/", response_model=List[UserResponse])
async def list_users(
    role: Optional[UserRole] = None,
    department: Optional[str] = None,
    search: Optional[str] = None,
    current_user: UserResponse = Depends(get_current_user)
):
    users_coll = get_collection("users")
    query = {}
    if role:
        query["role"] = role.value
    if department:
        query["department"] = department
    if search:
        query["$or"] = [
            {"full_name": {"$regex": search, "$options": "i"}},
            {"email": {"$regex": search, "$options": "i"}},
            {"roll_number": {"$regex": search, "$options": "i"}}
        ]
        
    cursor = users_coll.find(query).sort("full_name", 1)
    users = await cursor.to_list(length=300)
    
    projects_coll = get_collection("projects")
    results = []
    for u in users:
        u_id = str(u.get("_id") or u.get("id"))
        max_cap = int(u.get("max_guide_capacity", 6))
        curr_assigned = await projects_coll.count_documents({
            "guide_id": u_id,
            "status": {"$nin": ["Completed", "Archived", "Rejected", "REJECTED"]}
        })
        avail_slots = max(0, max_cap - curr_assigned)
        results.append(UserResponse(
            id=u_id,
            email=u["email"],
            full_name=u["full_name"],
            role=u["role"],
            department=u.get("department", "Computer Science & Engineering"),
            department_code=u.get("department_code", "CSE"),
            phone=u.get("phone"),
            roll_number=u.get("roll_number"),
            faculty_id=u.get("faculty_id"),
            designation=u.get("designation"),
            academic_year=u.get("academic_year", "2025-2026"),
            year=u.get("year", "IV"),
            section=u.get("section", "A"),
            assigned_class=u.get("assigned_class"),
            max_guide_capacity=max_cap,
            current_projects=curr_assigned,
            available_slots=avail_slots,
            specialization=u.get("specialization"),
            is_active=u.get("is_active", True),
            created_at=str(u.get("created_at", ""))
        ))
    return results

@router.post("/", response_model=UserResponse, status_code=status.HTTP_201_CREATED)
async def create_user(
    user_in: UserCreate,
    current_user: UserResponse = Depends(require_faculty)
):
    users_coll = get_collection("users")
    existing = await users_coll.find_one({"email": user_in.email.lower().strip()})
    if existing:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="A user with this email address already exists"
        )
        
    new_id = f"usr-{uuid.uuid4().hex[:8]}"
    doc = {
        "_id": new_id,
        "email": user_in.email.lower().strip(),
        "hashed_password": get_password_hash(user_in.password),
        "full_name": user_in.full_name.strip(),
        "role": user_in.role.value,
        "department": user_in.department,
        "phone": user_in.phone,
        "roll_number": user_in.roll_number,
        "designation": user_in.designation,
        "is_active": user_in.is_active,
        "created_at": datetime.now(timezone.utc).isoformat()
    }
    await users_coll.insert_one(doc)
    
    return UserResponse(
        id=new_id,
        email=doc["email"],
        full_name=doc["full_name"],
        role=doc["role"],
        department=doc["department"],
        phone=doc.get("phone"),
        roll_number=doc.get("roll_number"),
        designation=doc.get("designation"),
        is_active=doc["is_active"],
        created_at=doc["created_at"]
    )

@router.get("/{user_id}", response_model=UserResponse)
async def get_user_by_id(user_id: str, current_user: UserResponse = Depends(get_current_user)):
    users_coll = get_collection("users")
    user = await users_coll.find_one({"$or": [{"_id": user_id}, {"id": user_id}]})
    if not user:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found")
        
    u_id = str(user.get("_id") or user.get("id"))
    max_cap = int(user.get("max_guide_capacity", 6))
    curr_assigned = await get_collection("projects").count_documents({
        "guide_id": u_id,
        "status": {"$nin": ["Completed", "Archived", "Rejected", "REJECTED"]}
    })
    avail_slots = max(0, max_cap - curr_assigned)

    return UserResponse(
        id=u_id,
        email=user["email"],
        full_name=user["full_name"],
        role=user["role"],
        department=user.get("department", "Computer Science & Engineering"),
        department_code=user.get("department_code", "CSE"),
        phone=user.get("phone"),
        roll_number=user.get("roll_number"),
        faculty_id=user.get("faculty_id"),
        designation=user.get("designation"),
        academic_year=user.get("academic_year", "2025-2026"),
        year=user.get("year", "IV"),
        section=user.get("section", "A"),
        assigned_class=user.get("assigned_class"),
        max_guide_capacity=max_cap,
        current_projects=curr_assigned,
        available_slots=avail_slots,
        specialization=user.get("specialization"),
        is_active=user.get("is_active", True),
        created_at=str(user.get("created_at", ""))
    )

@router.put("/{user_id}", response_model=UserResponse)
async def update_user(
    user_id: str,
    user_update: UserUpdate,
    current_user: UserResponse = Depends(get_current_user)
):
    if current_user.id != user_id and current_user.role not in [UserRole.DEPARTMENT_ADMIN, UserRole.COORDINATOR, UserRole.HOD, UserRole.PROJECT_COORDINATOR, UserRole.SUPER_ADMIN]:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Permission denied")
        
    users_coll = get_collection("users")
    update_data = {k: v for k, v in user_update.model_dump().items() if v is not None}
    if not update_data:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="No fields provided for update")
        
    update_data["updated_at"] = datetime.now(timezone.utc).isoformat()
    result = await users_coll.update_one(
        {"$or": [{"_id": user_id}, {"id": user_id}]},
        {"$set": update_data}
    )
    if result.matched_count == 0:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found")
        
    user = await users_coll.find_one({"$or": [{"_id": user_id}, {"id": user_id}]})
    u_id = str(user.get("_id") or user.get("id"))
    max_cap = int(user.get("max_guide_capacity", 6))
    curr_assigned = await get_collection("projects").count_documents({
        "guide_id": u_id,
        "status": {"$nin": ["Completed", "Archived", "Rejected", "REJECTED"]}
    })
    avail_slots = max(0, max_cap - curr_assigned)

    return UserResponse(
        id=u_id,
        email=user["email"],
        full_name=user["full_name"],
        role=user["role"],
        department=user.get("department", "Computer Science & Engineering"),
        department_code=user.get("department_code", "CSE"),
        phone=user.get("phone"),
        roll_number=user.get("roll_number"),
        faculty_id=user.get("faculty_id"),
        designation=user.get("designation"),
        academic_year=user.get("academic_year", "2025-2026"),
        year=user.get("year", "IV"),
        section=user.get("section", "A"),
        assigned_class=user.get("assigned_class"),
        max_guide_capacity=max_cap,
        current_projects=curr_assigned,
        available_slots=avail_slots,
        specialization=user.get("specialization"),
        is_active=user.get("is_active", True),
        created_at=str(user.get("created_at", ""))
    )

@router.delete("/{user_id}")
async def delete_user(user_id: str, current_user: UserResponse = Depends(require_admin)):
    users_coll = get_collection("users")
    res = await users_coll.delete_one({"$or": [{"_id": user_id}, {"id": user_id}]})
    if res.deleted_count == 0:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found")
    return {"message": "User successfully deleted"}
