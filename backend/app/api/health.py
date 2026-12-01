from datetime import datetime, timezone
from typing import Dict, Any, Optional
from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel
from app.db.mongodb import get_collection
from app.auth.dependencies import get_current_user, require_admin
from app.schemas.user import UserResponse
from app.schemas.health import HealthScoreResponse, HealthCategory
from app.ai.health_engine import health_engine
from app.config import settings

router = APIRouter(prefix="/health", tags=["AI Health Scoring"])

class ThresholdConfig(BaseModel):
    threshold_healthy: float
    threshold_needs_attention: float
    weight_milestone: float
    weight_task: float
    weight_timeliness: float
    weight_review: float
    weight_github: float
    weight_feedback: float
    weight_activity_trend: float

@router.get("/project/{project_id}", response_model=HealthScoreResponse)
async def get_project_health(project_id: str, current_user: UserResponse = Depends(get_current_user)):
    db_projects = get_collection("projects")
    project = await db_projects.find_one({"$or": [{"project_id": project_id}, {"_id": project_id}]})
    if not project:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Project not found")
        
    p_code = project.get("project_id", project_id)
    
    # Gather live project signals
    milestones = await get_collection("milestones").find({"project_id": p_code}).to_list(100)
    tasks = await get_collection("tasks").find({"project_id": p_code}).to_list(200)
    submissions = await get_collection("submissions").find({"project_id": p_code}).to_list(100)
    reviews = await get_collection("reviews").find({"project_id": p_code}).to_list(50)
    git_data = await get_collection("git_activity").find_one({"project_id": p_code})
    
    feedbacks = []
    for m in milestones:
        if m.get("faculty_score") is not None:
            feedbacks.append({"score": float(m["faculty_score"]), "comment": m.get("faculty_feedback")})

    # Execute explainable AI engine
    result = health_engine.calculate_health(
        project_id=p_code,
        milestones=milestones,
        tasks=tasks,
        submissions=submissions,
        reviews=reviews,
        git_data=git_data or {},
        feedbacks=feedbacks
    )
    
    # Update cache in health_scores collection
    await get_collection("health_scores").update_one(
        {"project_id": p_code},
        {"$set": result.model_dump()},
        upsert=True
    )
    
    # Store calculated AI health metrics separately from official project status
    cat_val = result.category.value if hasattr(result.category, 'value') else str(result.category)
    await db_projects.update_one(
        {"$or": [{"project_id": p_code}, {"_id": p_code}]},
        {"$set": {
            "health_score": result.score,
            "health_category": cat_val,
            "ai_risk_level": "High" if cat_val == "AT RISK" else ("Medium" if cat_val == "NEEDS ATTENTION" else "Low"),
            "health_updated_at": datetime.now(timezone.utc).isoformat()
        }}
    )
        
    return result

@router.get("/config", response_model=ThresholdConfig)
async def get_health_config(current_user: UserResponse = Depends(get_current_user)):
    return ThresholdConfig(
        threshold_healthy=health_engine.th_healthy,
        threshold_needs_attention=health_engine.th_needs_attention,
        weight_milestone=health_engine.w_milestone,
        weight_task=health_engine.w_task,
        weight_timeliness=health_engine.w_timeliness,
        weight_review=health_engine.w_review,
        weight_github=health_engine.w_github,
        weight_feedback=health_engine.w_feedback,
        weight_activity_trend=health_engine.w_trend
    )

@router.put("/config", response_model=ThresholdConfig)
async def update_health_config(
    cfg: ThresholdConfig,
    current_user: UserResponse = Depends(require_admin)
):
    health_engine.th_healthy = cfg.threshold_healthy
    health_engine.th_needs_attention = cfg.threshold_needs_attention
    health_engine.w_milestone = cfg.weight_milestone
    health_engine.w_task = cfg.weight_task
    health_engine.w_timeliness = cfg.weight_timeliness
    health_engine.w_review = cfg.weight_review
    health_engine.w_github = cfg.weight_github
    health_engine.w_feedback = cfg.weight_feedback
    health_engine.w_trend = cfg.weight_activity_trend
    return cfg
