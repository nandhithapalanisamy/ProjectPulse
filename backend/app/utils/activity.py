import uuid
from datetime import datetime, timezone
from typing import Optional, Dict, Any, List
from app.db.mongodb import get_collection

async def log_project_activity(
    project_id: str,
    event_type: str,
    description: str,
    user_name: Optional[str] = None,
    user_role: Optional[str] = None,
    metadata: Optional[Dict[str, Any]] = None
):
    """
    Records an immutable activity log / timeline entry for a project.
    """
    try:
        coll = get_collection("audit_logs")
        doc = {
            "_id": f"act-{uuid.uuid4().hex[:10]}",
            "project_id": project_id,
            "event_type": event_type,
            "description": description,
            "user_name": user_name or "System",
            "user_role": user_role or "SYSTEM",
            "metadata": metadata or {},
            "timestamp": datetime.now(timezone.utc).isoformat()
        }
        await coll.insert_one(doc)
    except Exception as e:
        print(f"Error logging activity for project {project_id}: {e}")

async def send_notification(
    recipient_id: str,
    title: str,
    message: str,
    notif_type: str = "General Notice",
    project_id: Optional[str] = None,
    link: Optional[str] = None
):
    """
    Dispatches a persistent notification to a user.
    """
    try:
        coll = get_collection("notifications")
        doc = {
            "_id": f"notif-{uuid.uuid4().hex[:10]}",
            "recipient_id": recipient_id,
            "title": title,
            "message": message,
            "notification_type": notif_type,
            "project_id": project_id,
            "link": link or (f"/projects/{project_id}" if project_id else None),
            "is_read": False,
            "created_at": datetime.now(timezone.utc).isoformat()
        }
        await coll.insert_one(doc)
    except Exception as e:
        print(f"Error dispatching notification to {recipient_id}: {e}")

async def notify_team_members(
    project_id: str,
    title: str,
    message: str,
    notif_type: str = "General Notice",
    link: Optional[str] = None,
    exclude_user_id: Optional[str] = None
):
    """
    Sends notifications to all students on the project team.
    """
    try:
        teams_coll = get_collection("teams")
        team = await teams_coll.find_one({"project_id": project_id})
        if not team:
            # Fallback search by ID
            p = await get_collection("projects").find_one({"$or": [{"project_id": project_id}, {"_id": project_id}]})
            if p:
                team = await teams_coll.find_one({"project_id": p.get("project_id")})

        if team and team.get("members"):
            for m in team["members"]:
                s_id = m.get("student_id")
                if s_id and s_id != exclude_user_id:
                    await send_notification(
                        recipient_id=s_id,
                        title=title,
                        message=message,
                        notif_type=notif_type,
                        project_id=project_id,
                        link=link or f"/projects/{project_id}"
                    )
    except Exception as e:
        print(f"Error notifying team members on {project_id}: {e}")

async def notify_guide_and_coordinator(
    project_id: str,
    title: str,
    message: str,
    notif_type: str = "General Notice",
    link: Optional[str] = None
):
    """
    Notifies the assigned Guide and Capstone Coordinator.
    """
    try:
        p = await get_collection("projects").find_one({"$or": [{"project_id": project_id}, {"_id": project_id}]})
        if not p:
            return

        recipients = set()
        if p.get("guide_id"):
            recipients.add(p["guide_id"])
        if p.get("coordinator_id"):
            recipients.add(p["coordinator_id"])

        # If coordinator_id is default or missing, find coordinators
        if not p.get("coordinator_id"):
            coords = await get_collection("users").find({"role": "COORDINATOR"}).to_list(5)
            for c in coords:
                recipients.add(str(c.get("_id") or c.get("id")))

        for r_id in recipients:
            await send_notification(
                recipient_id=r_id,
                title=title,
                message=message,
                notif_type=notif_type,
                project_id=p.get("project_id", project_id),
                link=link or f"/projects/{p.get('project_id', project_id)}"
            )
    except Exception as e:
        print(f"Error notifying guide/coordinator on {project_id}: {e}")
