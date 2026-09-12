from datetime import datetime, timezone
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, status, Request
from pydantic import BaseModel, EmailStr
from app.db.mongodb import get_collection
from app.auth.jwt import verify_password, create_access_token
from app.auth.dependencies import get_current_user
from app.schemas.user import UserResponse, Token

router = APIRouter(prefix="/auth", tags=["Authentication"])

class LoginRequest(BaseModel):
    email: EmailStr
    password: str

@router.post("/login", response_model=Token)
async def login(request: Request):
    content_type = request.headers.get("content-type", "")
    email = None
    password = None

    if "application/json" in content_type:
        try:
            data = await request.json()
            email = data.get("email")
            password = data.get("password")
        except Exception:
            pass
    else:
        try:
            form = await request.form()
            email = form.get("username") or form.get("email")
            password = form.get("password")
        except Exception:
            pass

    if not email or not password:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Both email and password are required"
        )
        
    users_coll = get_collection("users")
    user = await users_coll.find_one({"email": email.lower().strip()})
    
    if not user or not verify_password(password, user.get("hashed_password", "")):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect email or password",
            headers={"WWW-Authenticate": "Bearer"},
        )
        
    if not user.get("is_active", True):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="User account is deactivated. Contact Department Administrator."
        )
        
    user_id = str(user.get("_id") or user.get("id"))
    token_data = {
        "sub": user_id,
        "email": user["email"],
        "role": user["role"],
        "name": user["full_name"]
    }
    
    access_token = create_access_token(data=token_data)
    
    user_response = UserResponse(
        id=user_id,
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
    
    return Token(access_token=access_token, token_type="bearer", user=user_response)

@router.get("/me", response_model=UserResponse)
async def get_me(current_user: UserResponse = Depends(get_current_user)):
    return current_user
