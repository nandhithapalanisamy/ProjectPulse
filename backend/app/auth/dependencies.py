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

def require_roles(allowed_roles: List[UserRole]):
    def role_checker(current_user: UserResponse = Depends(get_current_user)) -> UserResponse:
        if current_user.role not in allowed_roles:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Access denied: Requires one of roles {[r.value for r in allowed_roles]}"
            )
        return current_user
    return role_checker

# Role-specific dependency shortcuts
require_student = require_roles([UserRole.STUDENT])
require_guide = require_roles([UserRole.PROJECT_GUIDE])
require_coordinator = require_roles([UserRole.COORDINATOR])
require_admin = require_roles([UserRole.DEPARTMENT_ADMIN])
require_faculty = require_roles([UserRole.PROJECT_GUIDE, UserRole.COORDINATOR, UserRole.DEPARTMENT_ADMIN])
require_any_authenticated = get_current_user
