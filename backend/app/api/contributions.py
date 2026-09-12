from fastapi import APIRouter, Depends, HTTPException, status
from app.db.mongodb import get_collection
from app.auth.dependencies import get_current_user
from app.schemas.user import UserResponse
from app.schemas.health import ContributionAnalysisResponse
from app.ai.contribution_engine import contribution_engine

router = APIRouter(prefix="/contributions", tags=["Student Contribution Analysis"])

@router.get("/project/{project_id}", response_model=ContributionAnalysisResponse)
async def get_team_contributions(project_id: str, current_user: UserResponse = Depends(get_current_user)):
    team = await get_collection("teams").find_one({"project_id": project_id})
    if not team or not team.get("members"):
        # Fallback check by lower or project ID
        p = await get_collection("projects").find_one({"$or": [{"project_id": project_id}, {"_id": project_id}]})
        if p:
            team = await get_collection("teams").find_one({"project_id": p.get("project_id")})
            
    members = team.get("members", []) if team else []
    
    tasks = await get_collection("tasks").find({"project_id": project_id}).to_list(200)
    submissions = await get_collection("submissions").find({"project_id": project_id}).to_list(100)
    reviews = await get_collection("reviews").find({"project_id": project_id}).to_list(50)
    git_activity = await get_collection("git_activity").find_one({"project_id": project_id})
    
    analysis = contribution_engine.analyze_team_contributions(
        project_id=project_id,
        team_members=members,
        tasks=tasks,
        submissions=submissions,
        reviews=reviews,
        git_activity=git_activity or {}
    )
    
    return analysis
