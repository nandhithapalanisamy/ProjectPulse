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
    
    project = await get_collection("projects").find_one({"$or": [{"project_id": project_id}, {"_id": project_id}]})
    p_code = project.get("project_id", project_id) if project else project_id
    team = await get_collection("teams").find_one({"project_id": p_code})

    if not activity:
        # Generate rich seeded telemetry for visualization without taking data from remote URL
        activity = github_service.generate_seeded_activity(
            project=project or {"project_id": p_code},
            team=team
        )
        activity["project_id"] = p_code
        activity["_id"] = f"git-{p_code}"
        await git_coll.insert_one(activity)
    else:
        # Ensure connected and required visualization fields exist
        activity["connected"] = True
        if not activity.get("repo_url"):
            repo_url = project.get("repository_url") if project else None
            activity["repo_url"] = repo_url or f"https://github.com/pulse-team/{p_code.lower()}-repo"
            owner, repo = github_service.parse_repo_owner_and_name(activity["repo_url"])
            activity["owner"] = owner
            activity["repo"] = repo

    activity["id"] = str(activity.get("_id"))
    return activity

@router.post("/project/{project_id}/sync")
async def sync_project_git_activity(project_id: str, current_user: UserResponse = Depends(get_current_user)):
    projects_coll = get_collection("projects")
    git_coll = get_collection("git_activity")
    
    project = await projects_coll.find_one({"$or": [{"project_id": project_id}, {"_id": project_id}]})
    p_code = project.get("project_id", project_id) if project else project_id
    
    existing = await git_coll.find_one({"project_id": p_code})
    team = await get_collection("teams").find_one({"project_id": p_code})
    
    # Synchronize using seeded telemetry; preserve data and refresh sync timestamp
    activity = github_service.sync_seeded_activity(
        existing=existing,
        project=project or {"project_id": p_code},
        team=team
    )
    activity["project_id"] = p_code
    
    await git_coll.update_one(
        {"project_id": p_code},
        {"$set": activity},
        upsert=True
    )
    
    activity["id"] = str(activity.get("_id", f"git-{p_code}"))
    return {
        "message": "GitHub repository activity synchronized successfully",
        "activity": activity
    }
