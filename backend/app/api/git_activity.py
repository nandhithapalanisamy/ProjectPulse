from fastapi import APIRouter, Depends, HTTPException, status
from app.db.mongodb import get_collection
from app.auth.dependencies import get_current_user
from app.schemas.user import UserResponse
from app.integrations.github_service import github_service

router = APIRouter(prefix="/git", tags=["GitHub Integration"])

@router.get("/project/{project_id}")
async def get_project_git_activity(project_id: str, current_user: UserResponse = Depends(get_current_user)):
    git_coll = get_collection("git_activity")
    activity = await git_coll.find_one({"project_id": project_id})
    if not activity:
        project = await get_collection("projects").find_one({"$or": [{"project_id": project_id}, {"_id": project_id}]})
        if project and project.get("repository_url"):
            # Attempt initial fetch
            activity = await github_service.fetch_repository_activity(project["repository_url"])
            activity["project_id"] = project.get("project_id", project_id)
            activity["_id"] = f"git-{project_id}"
            await git_coll.insert_one(activity)
        else:
            return {
                "connected": False,
                "error": "No GitHub repository linked to this project",
                "commit_count": 0,
                "pull_requests_count": 0,
                "open_issues_count": 0,
                "days_since_last_commit": 999,
                "recent_commits": [],
                "contributors": {}
            }
            
    activity["id"] = str(activity.get("_id"))
    return activity

@router.post("/project/{project_id}/sync")
async def sync_project_git_activity(project_id: str, current_user: UserResponse = Depends(get_current_user)):
    projects_coll = get_collection("projects")
    git_coll = get_collection("git_activity")
    
    project = await projects_coll.find_one({"$or": [{"project_id": project_id}, {"_id": project_id}]})
    if not project:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Project not found")
        
    repo_url = project.get("repository_url")
    if not repo_url:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Project has no GitHub repository URL configured")
        
    activity = await github_service.fetch_repository_activity(repo_url)
    p_code = project.get("project_id", project_id)
    activity["project_id"] = p_code
    
    await git_coll.update_one(
        {"project_id": p_code},
        {"$set": activity},
        upsert=True
    )
    
    return {"message": "GitHub repository activity synchronized successfully", "activity": activity}
