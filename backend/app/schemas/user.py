from enum import Enum
from typing import Optional
from pydantic import BaseModel, EmailStr, Field

class UserRole(str, Enum):
    STUDENT = "STUDENT"
    PROJECT_GUIDE = "PROJECT_GUIDE"
    COORDINATOR = "COORDINATOR"
    PROJECT_COORDINATOR = "PROJECT_COORDINATOR"
    DEPARTMENT_ADMIN = "DEPARTMENT_ADMIN"
    HOD = "HOD"
    CLASS_ADVISOR = "CLASS_ADVISOR"
    SUPER_ADMIN = "SUPER_ADMIN"

class UserBase(BaseModel):
    email: EmailStr
    full_name: str
    role: UserRole
    department: str = "Computer Science & Engineering"
    department_code: Optional[str] = "CSE"
    phone: Optional[str] = None
    roll_number: Optional[str] = None # For students (Register Number)
    faculty_id: Optional[str] = None  # For faculty
    designation: Optional[str] = None # For faculty/guide/coordinator/HOD
    academic_year: Optional[str] = "2025-2026"
    year: Optional[str] = "IV"        # e.g. Year of study
    section: Optional[str] = "A"      # Section A, B, C
    assigned_class: Optional[str] = None # For Class Advisor (e.g. "IV AIML A")
    max_guide_capacity: Optional[int] = 6 # Max projects for guides
    current_projects: Optional[int] = 0   # Current assigned projects count
    specialization: Optional[str] = None  # Guide specialization
    is_active: bool = True

class UserCreate(UserBase):
    password: str

class UserRegister(BaseModel):
    full_name: str
    email: EmailStr
    password: str
    confirm_password: str
    role: UserRole = UserRole.STUDENT
    department: str = "Computer Science & Engineering"
    department_code: Optional[str] = None
    auth_key: Optional[str] = None # Required for elevated roles
    phone: Optional[str] = None
    roll_number: Optional[str] = None # Student Register Number
    faculty_id: Optional[str] = None  # Faculty ID
    designation: Optional[str] = None
    academic_year: Optional[str] = "2025-2026"
    year: Optional[str] = None
    section: Optional[str] = None
    assigned_class: Optional[str] = None
    max_guide_capacity: Optional[int] = 6
    specialization: Optional[str] = None

class UserUpdate(BaseModel):
    full_name: Optional[str] = None
    phone: Optional[str] = None
    roll_number: Optional[str] = None
    faculty_id: Optional[str] = None
    designation: Optional[str] = None
    department: Optional[str] = None
    department_code: Optional[str] = None
    academic_year: Optional[str] = None
    year: Optional[str] = None
    section: Optional[str] = None
    assigned_class: Optional[str] = None
    max_guide_capacity: Optional[int] = None
    current_projects: Optional[int] = None
    specialization: Optional[str] = None
    is_active: Optional[bool] = None

class UserInDB(UserBase):
    id: str
    created_at: str
    updated_at: Optional[str] = None

class UserResponse(UserBase):
    id: str
    created_at: str
    available_slots: Optional[int] = None

class GuideProfileResponse(BaseModel):
    id: str
    full_name: str
    email: str
    department: str
    department_code: Optional[str] = None
    designation: Optional[str] = None
    specialization: Optional[str] = None
    max_capacity: int = 6
    current_projects: int = 0
    available_slots: int = 6
    is_available: bool = True

class Token(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserResponse

class TokenPayload(BaseModel):
    sub: Optional[str] = None
    role: Optional[str] = None
    email: Optional[str] = None

