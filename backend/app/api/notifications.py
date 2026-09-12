from datetime import datetime, timezone
from typing import List
from fastapi import APIRouter, Depends, HTTPException, status
from app.db.mongodb import get_collection
from app.auth.dependencies import get_current_user
from app.schemas.user import UserResponse
from app.schemas.notification import NotificationResponse

router = APIRouter(prefix="/notifications", tags=["Notifications"])

@router.get("/", response_model=List[NotificationResponse])
async def get_my_notifications(current_user: UserResponse = Depends(get_current_user)):
    notifs_coll = get_collection("notifications")
    cursor = notifs_coll.find({"recipient_id": current_user.id}).sort("created_at", -1).limit(40)
    notifs = await cursor.to_list(40)
    
    return [
        NotificationResponse(
            id=str(n.get("_id")),
            recipient_id=n["recipient_id"],
            title=n["title"],
            message=n["message"],
            notification_type=n.get("notification_type", "General Notice"),
            project_id=n.get("project_id"),
            link=n.get("link"),
            is_read=n.get("is_read", False),
            created_at=str(n.get("created_at", ""))
        )
        for n in notifs
    ]

@router.put("/{notification_id}/read")
async def mark_as_read(notification_id: str, current_user: UserResponse = Depends(get_current_user)):
    notifs_coll = get_collection("notifications")
    res = await notifs_coll.update_one(
        {"_id": notification_id, "recipient_id": current_user.id},
        {"$set": {"is_read": True}}
    )
    if res.matched_count == 0:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Notification not found")
    return {"message": "Notification marked as read"}

@router.put("/mark-all-read")
async def mark_all_as_read(current_user: UserResponse = Depends(get_current_user)):
    notifs_coll = get_collection("notifications")
    await notifs_coll.update_many(
        {"recipient_id": current_user.id, "is_read": False},
        {"$set": {"is_read": True}}
    )
    return {"message": "All notifications marked as read"}
