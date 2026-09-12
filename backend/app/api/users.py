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
    
    return [
        UserResponse(
            id=str(u.get("_id") or u.get("id")),
            email=u["email"],
            full_name=u["full_name"],
            role=u["role"],
            department=u.get("department", "Computer Science & Engineering"),
            phone=u.get("phone"),
            roll_number=u.get("roll_number"),
            designation=u.get("designation"),
            is_active=u.get("is_active", True),
            created_at=str(u.get("created_at", ""))
        )
        for u in users
    ]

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
        
    return UserResponse(
        id=str(user.get("_id") or user.get("id")),
        email=user["email"],
        full_name=user["full_name"],
        role=user["role"],
        department=user.get("department", "Computer Science & Engineering"),
        phone=user.get("phone"),
        roll_number=user.get("roll_number"),
        designation=user.get("designation"),
        is_active=user.get("is_active", True),
        created_at=str(user.get("created_at", ""))
    )

@router.put("/{user_id}", response_model=UserResponse)
async def update_user(
    user_id: str,
    user_update: UserUpdate,
    current_user: UserResponse = Depends(get_current_user)
):
    # Only self or faculty can update
    if current_user.id != user_id and current_user.role not in [UserRole.DEPARTMENT_ADMIN, UserRole.COORDINATOR]:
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
    return UserResponse(
        id=str(user.get("_id") or user.get("id")),
        email=user["email"],
        full_name=user["full_name"],
        role=user["role"],
        department=user.get("department", "Computer Science & Engineering"),
        phone=user.get("phone"),
        roll_number=user.get("roll_number"),
        designation=user.get("designation"),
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
