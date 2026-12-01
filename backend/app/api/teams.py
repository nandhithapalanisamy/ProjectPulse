import uuid
from datetime import datetime, timezone
from fastapi import APIRouter, Depends, HTTPException, status
from app.db.mongodb import get_collection
from app.auth.dependencies import get_current_user
from app.schemas.user import UserResponse
from app.schemas.team import TeamResponse, TeamMemberAdd, TeamMemberUpdateRole, TeamMemberReplace, TeamLeaderChange, TeamRole

router = APIRouter(prefix="/teams", tags=["Teams"])

async def ensure_team_manager(project_id: str, current_user: UserResponse):
    role = current_user.role.value if hasattr(current_user.role, "value") else str(current_user.role)
    project = await get_collection("projects").find_one({"$or": [{"project_id": project_id}, {"_id": project_id}]})
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")
    allowed = {"COORDINATOR", "PROJECT_COORDINATOR", "HOD", "DEPARTMENT_ADMIN", "SUPER_ADMIN"}
    if role == "PROJECT_GUIDE" and str(project.get("guide_id")) != str(current_user.id):
        raise HTTPException(status_code=403, detail="Guide is not assigned to this project")
    if role not in allowed and role != "PROJECT_GUIDE":
        raise HTTPException(status_code=403, detail="You are not authorized to manage this team")
    return project

async def write_team_history(project_id: str, action: str, old_value, new_value, user: UserResponse, reason: str):
    await get_collection("team_history").insert_one({"project_id": project_id, "action": action, "old_value": old_value, "new_value": new_value, "changed_by": user.id, "changed_by_name": user.full_name, "changed_at": datetime.now(timezone.utc).isoformat(), "reason": reason})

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
    await ensure_team_manager(project_id, current_user)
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

    new_role = member_in.role.value if hasattr(member_in.role, "value") else str(member_in.role)
    members = list(team.get("members", []))
    if new_role == TeamRole.LEADER.value:
        old_leader = next((m for m in members if m.get("role") == TeamRole.LEADER.value and not m.get("is_former")), None)
        if old_leader:
            for m in members:
                if m.get("student_id") == old_leader.get("student_id"):
                    m["role"] = TeamRole.DEVELOPER.value
            await write_team_history(project_id, "leader_changed", old_leader, {"student_id": str(student.get("_id") or student.get("id")), "student_name": student["full_name"]}, current_user, "New leader assigned on member addition")

    new_member = {
        "student_id": str(student.get("_id") or student.get("id")),
        "student_name": student["full_name"],
        "student_email": student["email"],
        "roll_number": student.get("roll_number"),
        "role": new_role,
        "joined_at": datetime.now(timezone.utc).isoformat(),
        "is_former": False
    }
    members.append(new_member)
    
    await teams_coll.update_one(
        {"project_id": project_id},
        {
            "$set": {
                "members": members,
                "updated_at": datetime.now(timezone.utc).isoformat()
            }
        }
    )
    await write_team_history(project_id, "member_added", None, new_member, current_user, f"Added student {student['full_name']} as {new_role}")
    
    return await get_team(project_id, current_user)

@router.delete("/{project_id}/members/{student_id}", response_model=TeamResponse)
async def remove_team_member(
    project_id: str,
    student_id: str,
    current_user: UserResponse = Depends(get_current_user)
):
    await ensure_team_manager(project_id, current_user)
    teams_coll = get_collection("teams")
    now = datetime.now(timezone.utc).isoformat()
    team = await teams_coll.find_one({"project_id": project_id})
    member = next((m for m in (team or {}).get("members", []) if m.get("student_id") == student_id and not m.get("is_former")), None)
    if not member:
        raise HTTPException(status_code=404, detail="Active team member not found")
    await teams_coll.update_one(
        {"project_id": project_id, "members.student_id": student_id},
        {
            "$set": {"members.$.is_former": True, "members.$.removed_at": now, "updated_at": now}
        }
    )
    await write_team_history(project_id, "member_removed", member, {**member, "is_former": True, "removed_at": now}, current_user, "Member removed")
    return await get_team(project_id, current_user)

@router.put("/{project_id}/members/{student_id}/role", response_model=TeamResponse)
async def update_member_role(
    project_id: str,
    student_id: str,
    role_in: TeamMemberUpdateRole,
    current_user: UserResponse = Depends(get_current_user)
):
    await ensure_team_manager(project_id, current_user)
    teams_coll = get_collection("teams")
    team = await teams_coll.find_one({"project_id": project_id})
    if not team:
        raise HTTPException(status_code=404, detail="Team not found")
    target = next((m for m in team.get("members", []) if m.get("student_id") == student_id and not m.get("is_former")), None)
    if not target:
        raise HTTPException(status_code=404, detail="Student member not found in team")

    role_val = role_in.role.value if hasattr(role_in.role, "value") else str(role_in.role)
    now = datetime.now(timezone.utc).isoformat()
    members = list(team.get("members", []))
    if role_val == TeamRole.LEADER.value:
        old_leader = next((m for m in members if m.get("role") == TeamRole.LEADER.value and not m.get("is_former")), None)
        for m in members:
            if m.get("student_id") == student_id:
                m["role"] = TeamRole.LEADER.value
            elif m.get("role") == TeamRole.LEADER.value and not m.get("is_former"):
                m["role"] = TeamRole.DEVELOPER.value
        await write_team_history(project_id, "leader_changed", old_leader, target, current_user, "Role update designated new leader")
    else:
        for m in members:
            if m.get("student_id") == student_id:
                m["role"] = role_val
        await write_team_history(project_id, "role_updated", target.get("role"), role_val, current_user, f"Role changed to {role_val}")

    await teams_coll.update_one(
        {"project_id": project_id},
        {"$set": {"members": members, "updated_at": now}}
    )
        
    return await get_team(project_id, current_user)

@router.put("/{project_id}/members/{student_id}/replace", response_model=TeamResponse)
async def replace_team_member(project_id: str, student_id: str, replacement: TeamMemberReplace, current_user: UserResponse = Depends(get_current_user)):
    await ensure_team_manager(project_id, current_user)
    teams_coll = get_collection("teams")
    users_coll = get_collection("users")
    team = await teams_coll.find_one({"project_id": project_id})
    old_member = next((m for m in team.get("members", []) if m.get("student_id") == student_id and not m.get("is_former")), None)
    student = await users_coll.find_one({"$or": [{"_id": replacement.replacement_student_id}, {"id": replacement.replacement_student_id}]})
    if not old_member or not student:
        raise HTTPException(status_code=404, detail="Active member or replacement student not found")
    if any(m.get("student_id") == replacement.replacement_student_id and not m.get("is_former") for m in team.get("members", [])):
        raise HTTPException(status_code=400, detail="Replacement student is already active on this team")
    now = datetime.now(timezone.utc).isoformat()
    rep_role = replacement.role.value if hasattr(replacement.role, "value") else str(replacement.role)
    members = list(team.get("members", []))
    # If old member was leader and replacement is leader, or replacement assigned leader:
    if rep_role == TeamRole.LEADER.value or old_member.get("role") == TeamRole.LEADER.value:
        rep_role = TeamRole.LEADER.value
        for m in members:
            if m.get("role") == TeamRole.LEADER.value:
                m["role"] = TeamRole.DEVELOPER.value

    new_member = {
        "student_id": str(student.get("_id") or student.get("id")),
        "student_name": student["full_name"],
        "student_email": student["email"],
        "roll_number": student.get("roll_number"),
        "role": rep_role,
        "joined_at": now,
        "is_former": False
    }
    for m in members:
        if m.get("student_id") == student_id and not m.get("is_former"):
            m["is_former"] = True
            m["removed_at"] = now
            m["replaced_by"] = new_member["student_id"]

    members.append(new_member)
    await teams_coll.update_one(
        {"project_id": project_id},
        {"$set": {"members": members, "updated_at": now}}
    )
    await write_team_history(project_id, "member_replaced", old_member, new_member, current_user, replacement.reason)
    return await get_team(project_id, current_user)

@router.put("/{project_id}/leader", response_model=TeamResponse)
async def change_team_leader(project_id: str, payload: TeamLeaderChange, current_user: UserResponse = Depends(get_current_user)):
    await ensure_team_manager(project_id, current_user)
    teams_coll = get_collection("teams")
    team = await teams_coll.find_one({"project_id": project_id})
    target = next((m for m in team.get("members", []) if m.get("student_id") == payload.student_id and not m.get("is_former")), None)
    if not target:
        raise HTTPException(status_code=404, detail="Active member not found")
    old_leader = next((m for m in team.get("members", []) if m.get("role") == TeamRole.LEADER.value and not m.get("is_former")), None)
    now = datetime.now(timezone.utc).isoformat()
    members = [{**m, "role": TeamRole.LEADER.value if m.get("student_id") == payload.student_id else (TeamRole.DEVELOPER.value if m.get("role") == TeamRole.LEADER.value else m.get("role"))} for m in team.get("members", [])]
    await teams_coll.update_one({"project_id": project_id}, {"$set": {"members": members, "updated_at": now}})
    await write_team_history(project_id, "leader_changed", old_leader, target, current_user, payload.reason)
    return await get_team(project_id, current_user)

@router.get("/{project_id}/history")
async def get_team_history(project_id: str, current_user: UserResponse = Depends(get_current_user)):
    history = await get_collection("team_history").find({"project_id": project_id}).sort("changed_at", -1).to_list(100)
    for h in history:
        h["id"] = str(h.get("_id"))
        h["_id"] = str(h.get("_id"))
    return history
