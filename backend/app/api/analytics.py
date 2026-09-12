from datetime import datetime, timezone
from typing import Dict, Any, List
from fastapi import APIRouter, Depends
from app.db.mongodb import get_collection
from app.auth.dependencies import get_current_user
from app.schemas.user import UserResponse, UserRole
from app.schemas.health import HealthCategory

router = APIRouter(prefix="/analytics", tags=["Analytics & Dashboards"])

@router.get("/coordinator-overview")
async def get_coordinator_overview(current_user: UserResponse = Depends(get_current_user)):
    projects_coll = get_collection("projects")
    reviews_coll = get_collection("reviews")
    submissions_coll = get_collection("submissions")
    health_coll = get_collection("health_scores")
    users_coll = get_collection("users")
    
    all_projects = await projects_coll.find({}).to_list(200)
    total_projects = len(all_projects)
    active_projects = sum(1 for p in all_projects if p.get("status") in ["In Progress", "Needs Attention", "At Risk"])
    pending_approvals = sum(1 for p in all_projects if p.get("status") == "Pending Approval")
    
    # Health scores distribution
    all_health = await health_coll.find({}).to_list(200)
    h_map = {h["project_id"]: h.get("category") for h in all_health}
    
    healthy_count = 0
    needs_attn_count = 0
    at_risk_count = 0
    
    for p in all_projects:
        p_code = p.get("project_id", p.get("_id"))
        cat = h_map.get(p_code)
        if cat == HealthCategory.HEALTHY.value:
            healthy_count += 1
        elif cat == HealthCategory.NEEDS_ATTENTION.value or p.get("status") == "Needs Attention":
            needs_attn_count += 1
        elif cat == HealthCategory.AT_RISK.value or p.get("status") == "At Risk":
            at_risk_count += 1
        else:
            healthy_count += 1 # default initial baseline

    # Upcoming reviews
    upcoming_reviews = await reviews_coll.count_documents({"status": "Scheduled"})
    
    # Delayed submissions
    delayed_submissions = await submissions_coll.count_documents({"is_late": True})
    
    # Guide Workload
    guides = await users_coll.find({"role": UserRole.PROJECT_GUIDE.value}).to_list(100)
    workload = []
    for g in guides:
        g_id = str(g.get("_id") or g.get("id"))
        count = await projects_coll.count_documents({"guide_id": g_id})
        workload.append({
            "guide_id": g_id,
            "guide_name": g["full_name"],
            "department": g.get("department", "CSE"),
            "project_count": count
        })

    # Domain distribution
    domain_counts = {}
    for p in all_projects:
        d = p.get("domain", "Other")
        domain_counts[d] = domain_counts.get(d, 0) + 1
        
    domain_distribution = [{"domain": k, "count": v} for k, v in domain_counts.items()]

    return {
        "total_projects": total_projects,
        "active_projects": active_projects,
        "healthy_projects": healthy_count,
        "needs_attention": needs_attn_count,
        "at_risk": at_risk_count,
        "pending_approvals": pending_approvals,
        "upcoming_reviews": upcoming_reviews,
        "delayed_submissions": delayed_submissions,
        "health_distribution": [
            {"name": "Healthy", "value": healthy_count, "color": "#10b981"},
            {"name": "Needs Attention", "value": needs_attn_count, "color": "#f59e0b"},
            {"name": "At Risk", "value": at_risk_count, "color": "#ef4444"}
        ],
        "guide_workload": workload,
        "domain_distribution": domain_distribution
    }

@router.get("/guide-overview")
async def get_guide_overview(current_user: UserResponse = Depends(get_current_user)):
    projects_coll = get_collection("projects")
    reviews_coll = get_collection("reviews")
    submissions_coll = get_collection("submissions")
    health_coll = get_collection("health_scores")
    
    # Assigned projects
    query = {"guide_id": current_user.id} if current_user.role == UserRole.PROJECT_GUIDE else {}
    assigned_projects = await projects_coll.find(query).to_list(100)
    
    p_codes = [p.get("project_id", p.get("_id")) for p in assigned_projects]
    
    health_docs = await health_coll.find({"project_id": {"$in": p_codes}}).to_list(100)
    h_map = {h["project_id"]: h for h in health_docs}
    
    healthy = 0
    needs_attn = 0
    at_risk = 0
    
    for p_code in p_codes:
        h = h_map.get(p_code, {})
        cat = h.get("category")
        if cat == HealthCategory.HEALTHY.value:
            healthy += 1
        elif cat == HealthCategory.NEEDS_ATTENTION.value:
            needs_attn += 1
        elif cat == HealthCategory.AT_RISK.value:
            at_risk += 1
        else:
            healthy += 1
            
    upcoming_reviews = await reviews_coll.count_documents({
        "project_id": {"$in": p_codes},
        "status": "Scheduled"
    })
    
    pending_submissions = await submissions_coll.count_documents({
        "project_id": {"$in": p_codes},
        "status": "Submitted"
    })
    
    recent_submissions = await submissions_coll.find({
        "project_id": {"$in": p_codes}
    }).sort("submission_date", -1).limit(5).to_list(5)

    return {
        "assigned_projects_count": len(assigned_projects),
        "healthy_count": healthy,
        "needs_attention_count": needs_attn,
        "at_risk_count": at_risk,
        "upcoming_reviews_count": upcoming_reviews,
        "pending_submissions_count": pending_submissions,
        "recent_submissions": recent_submissions
    }

@router.get("/student-overview")
async def get_student_overview(current_user: UserResponse = Depends(get_current_user)):
    teams_coll = get_collection("teams")
    projects_coll = get_collection("projects")
    tasks_coll = get_collection("tasks")
    milestones_coll = get_collection("milestones")
    reviews_coll = get_collection("reviews")
    health_coll = get_collection("health_scores")
    
    # Find student's team & project
    team = await teams_coll.find_one({"members.student_id": current_user.id})
    if not team:
        return {
            "has_project": False,
            "project": None,
            "team": None,
            "health_score": None,
            "tasks_summary": {"total": 0, "completed": 0},
            "current_milestone": None,
            "upcoming_deadline": None
        }
        
    p_code = team["project_id"]
    project = await projects_coll.find_one({"$or": [{"project_id": p_code}, {"_id": p_code}]})
    health = await health_coll.find_one({"project_id": p_code})
    
    tasks = await tasks_coll.find({"project_id": p_code}).to_list(100)
    my_tasks = [t for t in tasks if t.get("assigned_student_id") == current_user.id]
    completed_my_tasks = sum(1 for t in my_tasks if t.get("status") == "COMPLETED")
    
    # Current active milestone
    milestones = await milestones_coll.find({"project_id": p_code}).sort("order_index", 1).to_list(50)
    current_m = None
    for m in milestones:
        if m.get("status") in ["In Progress", "Not Started", "Submitted"]:
            current_m = m
            break
    if not current_m and milestones:
        current_m = milestones[-1]

    # Upcoming review
    upcoming_review = await reviews_coll.find_one({
        "project_id": p_code,
        "status": "Scheduled"
    }, sort=[("scheduled_date", 1)])

    # Recent guide feedback
    recent_feedback = None
    for m in reversed(milestones):
        if m.get("faculty_feedback"):
            recent_feedback = {
                "milestone": m.get("title"),
                "feedback": m.get("faculty_feedback"),
                "score": m.get("faculty_score")
            }
            break

    return {
        "has_project": True,
        "project": project,
        "team": team,
        "health_score": health.get("score") if health else 78.0,
        "health_category": health.get("category") if health else "HEALTHY",
        "tasks_summary": {
            "total_assigned": len(my_tasks),
            "completed": completed_my_tasks,
            "team_total": len(tasks),
            "team_completed": sum(1 for t in tasks if t.get("status") == "COMPLETED")
        },
        "current_milestone": current_m,
        "upcoming_review": upcoming_review,
        "recent_feedback": recent_feedback,
        "next_deadline": current_m.get("due_date") if current_m else project.get("expected_completion_date")
    }
