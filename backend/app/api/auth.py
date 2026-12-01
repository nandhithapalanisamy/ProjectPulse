import uuid
from datetime import datetime, timezone
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, status, Request
from pydantic import BaseModel, EmailStr
from app.db.mongodb import get_collection
from app.auth.jwt import verify_password, get_password_hash, create_access_token
from app.auth.dependencies import get_current_user
from app.schemas.user import UserResponse, Token, UserRegister, UserRole
from app.utils.activity import send_notification

router = APIRouter(prefix="/auth", tags=["Authentication"])

class LoginRequest(BaseModel):
    email: EmailStr
    password: str

VALID_PRIVILEGED_KEYS = {
    "PULSE2026",
    "PULSE-FACULTY-2026",
    "PULSE-COORD-2026",
    "PULSE-ADMIN-2026",
    "Pulse@123",
    "CSE-ADMIN-KEY",
    "Pulse@Auth2026"
}

@router.post("/register", response_model=UserResponse, status_code=status.HTTP_201_CREATED)
async def register_user(reg: UserRegister):
    users_coll = get_collection("users")
    clean_email = reg.email.lower().strip()

    # 1. Validation
    if reg.password != reg.confirm_password:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Password and Confirm Password do not match."
        )

    if len(reg.password) < 6:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Password must be at least 6 characters long."
        )

    if not reg.full_name or len(reg.full_name.strip()) < 2:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Full Name is required."
        )

    # 2. Check if email already registered
    existing_user = await users_coll.find_one({"email": clean_email})
    if existing_user:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="An account with this institutional email already exists. Please log in."
        )

    # 3. Privileged role authorization check
    privileged_roles = [
        UserRole.PROJECT_GUIDE, 
        UserRole.COORDINATOR, 
        UserRole.PROJECT_COORDINATOR, 
        UserRole.DEPARTMENT_ADMIN, 
        UserRole.HOD, 
        UserRole.CLASS_ADVISOR, 
        UserRole.SUPER_ADMIN
    ]
    if reg.role in privileged_roles:
        provided_key = (reg.auth_key or "").strip()
        if not provided_key:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Department Authorization Passkey is required to register for Faculty, Coordinator, Class Advisor, HOD, or Administrator roles. Contact your Department Office."
            )
        if provided_key not in VALID_PRIVILEGED_KEYS:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Invalid Department Authorization Passkey. Please verify with your department office."
            )

    # 4. Generate user ID
    prefix_map = {
        UserRole.STUDENT: "usr-stud",
        UserRole.PROJECT_GUIDE: "usr-guide",
        UserRole.COORDINATOR: "usr-coord",
        UserRole.PROJECT_COORDINATOR: "usr-coord",
        UserRole.CLASS_ADVISOR: "usr-adv",
        UserRole.HOD: "usr-hod",
        UserRole.DEPARTMENT_ADMIN: "usr-hod",
        UserRole.SUPER_ADMIN: "usr-sadmin"
    }
    prefix = prefix_map.get(reg.role, "usr")
    user_id = f"{prefix}-{uuid.uuid4().hex[:8]}"

    # Keep exact registered role
    normalized_role = reg.role.value

    # Default designations
    designation = reg.designation
    if not designation:
        if reg.role == UserRole.PROJECT_GUIDE:
            designation = "Assistant Professor (Project Guide)"
        elif reg.role in [UserRole.COORDINATOR, UserRole.PROJECT_COORDINATOR]:
            designation = "Associate Professor & Capstone Coordinator"
        elif reg.role in [UserRole.DEPARTMENT_ADMIN, UserRole.HOD]:
            designation = "Professor & Head of Department"
        elif reg.role == UserRole.CLASS_ADVISOR:
            designation = "Assistant Professor & Class Advisor"
        elif reg.role == UserRole.SUPER_ADMIN:
            designation = "System Administrator"

    dept_code = reg.department_code
    if not dept_code:
        dept_str = (reg.department or "").upper()
        if "ARTIFICIAL INTELLIGENCE & MACHINE LEARNING" in dept_str or "AIML" in dept_str:
            dept_code = "AIML"
        elif "ARTIFICIAL INTELLIGENCE & DATA SCIENCE" in dept_str or "AI&DS" in dept_str or "AIDS" in dept_str:
            dept_code = "AI&DS"
        elif "ELECTRONICS" in dept_str or "ECE" in dept_str:
            dept_code = "ECE"
        elif "ELECTRICAL" in dept_str or "EEE" in dept_str:
            dept_code = "EEE"
        elif "MECHANICAL" in dept_str or "MECH" in dept_str:
            dept_code = "MECH"
        elif "CIVIL" in dept_str:
            dept_code = "CIVIL"
        else:
            dept_code = "CSE"

    max_guide_capacity = reg.max_guide_capacity or 6
    now_iso = datetime.now(timezone.utc).isoformat()
    new_user_doc = {
        "_id": user_id,
        "id": user_id,
        "email": clean_email,
        "hashed_password": get_password_hash(reg.password),
        "full_name": reg.full_name.strip(),
        "role": normalized_role,
        "department": reg.department or "Computer Science & Engineering",
        "department_code": dept_code,
        "phone": reg.phone,
        "roll_number": reg.roll_number,
        "faculty_id": reg.faculty_id,
        "designation": designation,
        "academic_year": reg.academic_year or "2025-2026",
        "year": reg.year,
        "section": reg.section,
        "assigned_class": reg.assigned_class,
        "max_guide_capacity": max_guide_capacity,
        "current_projects": 0,
        "specialization": reg.specialization or "Academic Project Supervision",
        "is_active": True,
        "created_at": now_iso
    }
    await users_coll.insert_one(new_user_doc)

    # Send welcome notification
    await send_notification(
        recipient_id=user_id,
        title="Welcome to ProjectPulse",
        message=f"Your account as {normalized_role.replace('_', ' ')} has been successfully created. Explore your workspace.",
        notif_type="General Notice"
    )

    return UserResponse(
        id=user_id,
        email=clean_email,
        full_name=new_user_doc["full_name"],
        role=new_user_doc["role"],
        department=new_user_doc["department"],
        department_code=dept_code,
        phone=new_user_doc.get("phone"),
        roll_number=new_user_doc.get("roll_number"),
        faculty_id=new_user_doc.get("faculty_id"),
        designation=new_user_doc.get("designation"),
        academic_year=new_user_doc.get("academic_year"),
        year=new_user_doc.get("year"),
        section=new_user_doc.get("section"),
        assigned_class=new_user_doc.get("assigned_class"),
        max_guide_capacity=new_user_doc.get("max_guide_capacity"),
        current_projects=0,
        available_slots=max_guide_capacity,
        specialization=new_user_doc.get("specialization"),
        is_active=True,
        created_at=now_iso
    )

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
            detail="Both institutional email and password are required"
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
    
    projects_coll = get_collection("projects")
    curr_projects = await projects_coll.count_documents({
        "guide_id": user_id,
        "status": {"$nin": ["Completed", "Archived", "Rejected", "REJECTED"]}
    })
    max_cap = int(user.get("max_guide_capacity", 6))
    avail_slots = max(0, max_cap - curr_projects)

    user_response = UserResponse(
        id=user_id,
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
        current_projects=curr_projects,
        available_slots=avail_slots,
        specialization=user.get("specialization"),
        is_active=user.get("is_active", True),
        created_at=str(user.get("created_at", ""))
    )
    
    return Token(access_token=access_token, token_type="bearer", user=user_response)

@router.get("/me", response_model=UserResponse)
async def get_me(current_user: UserResponse = Depends(get_current_user)):
    return current_user
