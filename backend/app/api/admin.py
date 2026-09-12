import uuid
from datetime import datetime, timezone
from typing import List, Dict, Any
from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel
from app.db.mongodb import get_collection
from app.db.seed import seed_database
from app.auth.dependencies import require_admin
from app.schemas.user import UserResponse

router = APIRouter(prefix="/admin", tags=["Admin"])

class SystemConfig(BaseModel):
    department_name: str = "Computer Science & Engineering"
    academic_year: str = "2025-2026"
    current_semester: int = 8
    project_cycle_status: str = "Phase 2 Mid-Term Evaluations"
    max_students_per_team: int = 4
    min_students_per_team: int = 2
    allow_student_project_registration: bool = True

@router.get("/config")
async def get_system_config(current_user: UserResponse = Depends(require_admin)):
    config_coll = get_collection("system_config")
    cfg = await config_coll.find_one({"_id": "current_settings"})
    if not cfg:
        default_cfg = SystemConfig().model_dump()
        default_cfg["_id"] = "current_settings"
        default_cfg["updated_at"] = datetime.now(timezone.utc).isoformat()
        await config_coll.insert_one(default_cfg)
        return default_cfg
    return cfg

@router.put("/config")
async def update_system_config(
    cfg_in: SystemConfig,
    current_user: UserResponse = Depends(require_admin)
):
    config_coll = get_collection("system_config")
    doc = cfg_in.model_dump()
    doc["updated_at"] = datetime.now(timezone.utc).isoformat()
    await config_coll.update_one(
        {"_id": "current_settings"},
        {"$set": doc},
        upsert=True
    )
    return doc

@router.post("/seed")
async def trigger_seed(current_user: UserResponse = Depends(require_admin)):
    await seed_database(force_refresh=True)
    return {"message": "Department demo data successfully re-seeded into MongoDB!"}

@router.get("/system-stats")
async def get_system_stats(current_user: UserResponse = Depends(require_admin)):
    users_coll = get_collection("users")
    projects_coll = get_collection("projects")
    teams_coll = get_collection("teams")
    submissions_coll = get_collection("submissions")
    reviews_coll = get_collection("reviews")

    return {
        "users_count": await users_coll.count_documents({}),
        "students_count": await users_coll.count_documents({"role": "STUDENT"}),
        "guides_count": await users_coll.count_documents({"role": "PROJECT_GUIDE"}),
        "coordinators_count": await users_coll.count_documents({"role": "COORDINATOR"}),
        "projects_count": await projects_coll.count_documents({}),
        "teams_count": await teams_coll.count_documents({}),
        "submissions_count": await submissions_coll.count_documents({}),
        "reviews_count": await reviews_coll.count_documents({})
    }
