from enum import Enum
from typing import Optional
from pydantic import BaseModel, EmailStr, Field

class UserRole(str, Enum):
    STUDENT = "STUDENT"
    PROJECT_GUIDE = "PROJECT_GUIDE"
    COORDINATOR = "COORDINATOR"
    DEPARTMENT_ADMIN = "DEPARTMENT_ADMIN"

class UserBase(BaseModel):
    email: EmailStr
    full_name: str
    role: UserRole
    department: str = "Computer Science & Engineering"
    phone: Optional[str] = None
    roll_number: Optional[str] = None # For students
    designation: Optional[str] = None # For faculty/guide/coordinator
    is_active: bool = True

class UserCreate(UserBase):
    password: str

class UserUpdate(BaseModel):
    full_name: Optional[str] = None
    phone: Optional[str] = None
    roll_number: Optional[str] = None
    designation: Optional[str] = None
    department: Optional[str] = None
    is_active: Optional[bool] = None

class UserInDB(UserBase):
    id: str
    created_at: str
    updated_at: Optional[str] = None

class UserResponse(UserBase):
    id: str
    created_at: str

class Token(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserResponse

class TokenPayload(BaseModel):
    sub: Optional[str] = None
    role: Optional[str] = None
    email: Optional[str] = None
