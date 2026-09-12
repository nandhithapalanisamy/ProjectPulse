import uuid
from datetime import datetime, timezone
from fastapi import APIRouter, Depends, HTTPException, status
from app.db.mongodb import get_collection
from app.auth.dependencies import get_current_user
from app.schemas.user import UserResponse
from app.schemas.team import TeamResponse, TeamMemberAdd, TeamMemberUpdateRole, TeamRole

router = APIRouter(prefix="/teams", tags=["Teams"])

@router.get("/{project_id}", response_model=TeamResponse)
async def get_team(project_id: str, current_user: UserResponse = Depends(get_current_user)):
    teams_coll = get_collection("teams")
    team = await teams_coll.find_one({"project_id": project_id})
    if not team:
        # Create empty team container if missing
        team = {
            "_id": f"team-{uuid.uuid4().hex[:8]}",
            "project_id": project_id,
            "name": f"Team {project_id}",
            "members": [],
            "created_at": datetime.now(timezone.utc).isoformat()
        }
        await teams_coll.insert_one(team)
        
    return TeamResponse(
        id=str(team.get("_id")),
        project_id=team["project_id"],
        name=team.get("name", f"Team {project_id}"),
        members=team.get("members", []),
        created_at=str(team.get("created_at", "")),
        updated_at=team.get("updated_at")
    )

@router.post("/{project_id}/members", response_model=TeamResponse)
async def add_team_member(
    project_id: str,
    member_in: TeamMemberAdd,
    current_user: UserResponse = Depends(get_current_user)
):
    teams_coll = get_collection("teams")
    users_coll = get_collection("users")
    
    student = await users_coll.find_one({"$or": [{"_id": member_in.student_id}, {"id": member_in.student_id}]})
    if not student:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Student user not found")
        
    team = await teams_coll.find_one({"project_id": project_id})
    if not team:
        team = {
            "_id": f"team-{uuid.uuid4().hex[:8]}",
            "project_id": project_id,
            "name": f"Team {project_id}",
            "members": [],
            "created_at": datetime.now(timezone.utc).isoformat()
        }
        await teams_coll.insert_one(team)

    # Check if student already in team
    for m in team.get("members", []):
        if m.get("student_id") == member_in.student_id:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Student is already a member of this project team")

    new_member = {
        "student_id": str(student.get("_id") or student.get("id")),
        "student_name": student["full_name"],
        "student_email": student["email"],
        "roll_number": student.get("roll_number"),
        "role": member_in.role.value if hasattr(member_in.role, "value") else str(member_in.role),
        "joined_at": datetime.now(timezone.utc).isoformat()
    }
    
    await teams_coll.update_one(
        {"project_id": project_id},
        {
            "$push": {"members": new_member},
            "$set": {"updated_at": datetime.now(timezone.utc).isoformat()}
        }
    )
    
    return await get_team(project_id, current_user)

@router.delete("/{project_id}/members/{student_id}", response_model=TeamResponse)
async def remove_team_member(
    project_id: str,
    student_id: str,
    current_user: UserResponse = Depends(get_current_user)
):
    teams_coll = get_collection("teams")
    await teams_coll.update_one(
        {"project_id": project_id},
        {
            "$pull": {"members": {"student_id": student_id}},
            "$set": {"updated_at": datetime.now(timezone.utc).isoformat()}
        }
    )
    return await get_team(project_id, current_user)

@router.put("/{project_id}/members/{student_id}/role", response_model=TeamResponse)
async def update_member_role(
    project_id: str,
    student_id: str,
    role_in: TeamMemberUpdateRole,
    current_user: UserResponse = Depends(get_current_user)
):
    teams_coll = get_collection("teams")
    role_val = role_in.role.value if hasattr(role_in.role, "value") else str(role_in.role)
    
    res = await teams_coll.update_one(
        {"project_id": project_id, "members.student_id": student_id},
        {
            "$set": {
                "members.$.role": role_val,
                "updated_at": datetime.now(timezone.utc).isoformat()
            }
        }
    )
    if res.matched_count == 0:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Student member not found in team")
        
    return await get_team(project_id, current_user)
