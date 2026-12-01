import logging
from pymongo import ASCENDING, DESCENDING
from app.db.mongodb import get_database, db_manager

logger = logging.getLogger(__name__)

async def create_indexes():
    db = get_database()
    logger.info("Setting up MongoDB indexes...")
    
    try:
        # Users
        await db.users.create_index([("email", ASCENDING)], unique=True)
        await db.users.create_index([("role", ASCENDING)])
        await db.users.create_index([("department", ASCENDING)])
        
        # Projects
        await db.projects.create_index([("project_id", ASCENDING)], unique=True)
        await db.projects.create_index([("status", ASCENDING)])
        await db.projects.create_index([("guide_id", ASCENDING)])
        await db.projects.create_index([("coordinator_id", ASCENDING)])
        await db.projects.create_index([("academic_year", ASCENDING)])
        await db.projects.create_index([("domain", ASCENDING)])
        
        # Teams
        await db.teams.create_index([("project_id", ASCENDING)], unique=True)
        await db.teams.create_index([("members.student_id", ASCENDING)])
        
        # Milestones
        await db.milestones.create_index([("project_id", ASCENDING)])
        await db.milestones.create_index([("status", ASCENDING)])
        await db.milestones.create_index([("due_date", ASCENDING)])
        
        # Tasks
        await db.tasks.create_index([("project_id", ASCENDING)])
        await db.tasks.create_index([("milestone_id", ASCENDING)])
        await db.tasks.create_index([("assigned_student_id", ASCENDING)])
        await db.tasks.create_index([("status", ASCENDING)])
        
        # Submissions
        await db.submissions.create_index([("project_id", ASCENDING)])
        await db.submissions.create_index([("milestone_id", ASCENDING)])
        await db.submissions.create_index([("submitted_by", ASCENDING)])
        
        # Reviews
        await db.reviews.create_index([("project_id", ASCENDING)])
        await db.reviews.create_index([("project_id", ASCENDING), ("review_stage", ASCENDING)], unique=True)
        await db.reviews.create_index([("scheduled_date", ASCENDING)])
        await db.review_history.create_index([("review_id", ASCENDING), ("timestamp", DESCENDING)])
        await db.correction_requests.create_index([("review_id", ASCENDING), ("status", ASCENDING)])
        await db.team_history.create_index([("project_id", ASCENDING), ("changed_at", DESCENDING)])
        await db.guide_assignments.create_index([("project_id", ASCENDING), ("changed_at", DESCENDING)])
        
        # Health scores
        await db.health_scores.create_index([("project_id", ASCENDING)], unique=True)
        await db.health_scores.create_index([("health_category", ASCENDING)])
        await db.health_scores.create_index([("score", ASCENDING)])
        
        # Git activity
        await db.git_activity.create_index([("project_id", ASCENDING)])
        
        # Notifications
        await db.notifications.create_index([("recipient_id", ASCENDING)])
        await db.notifications.create_index([("is_read", ASCENDING)])
        await db.notifications.create_index([("created_at", DESCENDING)])
        
        # Audit logs
        await db.audit_logs.create_index([("timestamp", DESCENDING)])
        await db.audit_logs.create_index([("user_id", ASCENDING)])
        
        logger.info("MongoDB indexes created successfully.")
    except Exception as e:
        logger.warning(f"Index creation notice: {e}")
