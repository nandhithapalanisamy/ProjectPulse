from typing import List
from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
from bson import ObjectId
from app.auth.jwt import decode_access_token
from app.db.mongodb import get_collection
from app.schemas.user import UserResponse, UserRole

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/api/v1/auth/login")

async def get_current_user(token: str = Depends(oauth2_scheme)) -> UserResponse:
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate authentication credentials",
        headers={"WWW-Authenticate": "Bearer"},
    )
    payload = decode_access_token(token)
    if payload is None:
        raise credentials_exception
    user_id: str = payload.get("sub")
    if user_id is None:
        raise credentials_exception
    
    users_coll = get_collection("users")
    # Try finding by string ID or ObjectId
    user = await users_coll.find_one({"$or": [{"_id": user_id}, {"id": user_id}]})
    if not user:
        try:
            user = await users_coll.find_one({"_id": ObjectId(user_id)})
        except Exception:
            user = None
            
    if user is None:
        raise credentials_exception
    
    if not user.get("is_active", True):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Inactive user")
        
    user_id_str = str(user.get("_id") or user.get("id"))
    max_cap = int(user.get("max_guide_capacity", 6))
    curr_proj = int(user.get("current_projects", 0))
    avail_slots = max(0, max_cap - curr_proj)

    return UserResponse(
        id=user_id_str,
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
        current_projects=curr_proj,
        available_slots=avail_slots,
        specialization=user.get("specialization"),
        is_active=user.get("is_active", True),
        created_at=str(user.get("created_at", ""))
    )

def require_roles(allowed_roles: List[UserRole]):
    # Normalize aliases: if COORDINATOR is in list, also allow PROJECT_COORDINATOR and vice versa.
    # If DEPARTMENT_ADMIN in list, also allow HOD and vice versa.
    # SUPER_ADMIN is always permitted for elevated actions.
    expanded = set(r.value if hasattr(r, 'value') else str(r) for r in allowed_roles)
    if "COORDINATOR" in expanded:
        expanded.add("PROJECT_COORDINATOR")
    if "PROJECT_COORDINATOR" in expanded:
        expanded.add("COORDINATOR")
    if "DEPARTMENT_ADMIN" in expanded:
        expanded.add("HOD")
    if "HOD" in expanded:
        expanded.add("DEPARTMENT_ADMIN")
    expanded.add("SUPER_ADMIN")

    def role_checker(current_user: UserResponse = Depends(get_current_user)) -> UserResponse:
        user_role_str = current_user.role.value if hasattr(current_user.role, 'value') else str(current_user.role)
        if user_role_str not in expanded:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Access denied: Role '{user_role_str}' does not satisfy required roles {[r.value for r in allowed_roles]}"
            )
        return current_user
    return role_checker

# Role-specific dependency shortcuts
require_student = require_roles([UserRole.STUDENT])
require_guide = require_roles([UserRole.PROJECT_GUIDE])
require_coordinator = require_roles([UserRole.COORDINATOR, UserRole.PROJECT_COORDINATOR])
require_admin = require_roles([UserRole.DEPARTMENT_ADMIN, UserRole.HOD])
require_hod = require_roles([UserRole.HOD, UserRole.DEPARTMENT_ADMIN])
require_class_advisor = require_roles([UserRole.CLASS_ADVISOR])
require_faculty = require_roles([
    UserRole.PROJECT_GUIDE, 
    UserRole.COORDINATOR, 
    UserRole.PROJECT_COORDINATOR, 
    UserRole.DEPARTMENT_ADMIN, 
    UserRole.HOD, 
    UserRole.CLASS_ADVISOR
])
require_any_authenticated = get_current_user
