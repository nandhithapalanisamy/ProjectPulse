import io
import csv
from datetime import datetime, timezone
from typing import List, Optional, Dict, Any
from fastapi import APIRouter, Depends, HTTPException, status, Query, Response
from app.db.mongodb import get_collection
from app.auth.dependencies import get_current_user
from app.schemas.user import UserResponse

router = APIRouter(prefix="/reports", tags=["Reports"])

@router.get("/summary")
async def get_reports_summary(
    department: Optional[str] = None,
    academic_year: Optional[str] = None,
    current_user: UserResponse = Depends(get_current_user)
):
    projects_coll = get_collection("projects")
    reviews_coll = get_collection("reviews")
    subs_coll = get_collection("submissions")
    users_coll = get_collection("users")
    teams_coll = get_collection("teams")

    role = current_user.role.value if hasattr(current_user.role, 'value') else str(current_user.role)
    dept = department or current_user.department

    query = {}
    if role not in ["SUPER_ADMIN"]:
        query["$or"] = [{"department": dept}, {"department_code": current_user.department_code}]
    if academic_year:
        query["academic_year"] = academic_year

    projects = await projects_coll.find(query).to_list(500)
    total_projects = len(projects)

    # Stages breakdown
    stage_counts = {f"Review {i}": 0 for i in range(7)}
    for p in projects:
        stg = p.get("current_stage", "Review 0")
        if stg in stage_counts:
            stage_counts[stg] += 1
        else:
            stage_counts["Review 0"] += 1

    # Health distribution
    from app.api.projects import compute_dynamic_project_metrics
    healthy = 0
    attention = 0
    at_risk = 0
    total_comp = 0.0

    for p in projects:
        p_code = p.get("project_id", p.get("_id"))
        score, cat, comp = await compute_dynamic_project_metrics(p_code, p)
        total_comp += comp
        if cat == "HEALTHY":
            healthy += 1
        elif cat == "NEEDS ATTENTION":
            attention += 1
        else:
            at_risk += 1

    avg_completion = round(total_comp / total_projects, 1) if total_projects > 0 else 0.0

    # Reviews summary
    p_codes = [p.get("project_id", p.get("_id")) for p in projects]
    reviews = await reviews_coll.find({"project_id": {"$in": p_codes}}).to_list(1000)
    completed_reviews = [r for r in reviews if r.get("overall_marks") is not None]
    avg_review_score = round(sum(r["overall_marks"] for r in completed_reviews) / len(completed_reviews), 1) if completed_reviews else 0.0

    # Submissions summary
    subs = await subs_coll.find({"project_id": {"$in": p_codes}}).to_list(1000)
    total_subs = len(subs)
    approved_subs = len([s for s in subs if s.get("status") in ["Approved", "APPROVED"]])
    late_subs = len([s for s in subs if s.get("is_late")])

    guides_count = await users_coll.count_documents({"role": "PROJECT_GUIDE", "$or": [{"department": dept}, {"department_code": current_user.department_code}]})
    students_count = await users_coll.count_documents({"role": "STUDENT", "$or": [{"department": dept}, {"department_code": current_user.department_code}]})

    return {
        "department": dept,
        "academic_year": academic_year or "2025-2026",
        "total_projects": total_projects,
        "average_completion_percentage": avg_completion,
        "health_distribution": {
            "healthy": healthy,
            "needs_attention": attention,
            "at_risk": at_risk
        },
        "stage_breakdown": stage_counts,
        "reviews_metrics": {
            "total_conducted": len(completed_reviews),
            "average_score": avg_review_score
        },
        "submissions_metrics": {
            "total": total_subs,
            "approved": approved_subs,
            "late": late_subs
        },
        "personnel": {
            "students": students_count,
            "guides": guides_count
        }
    }

@router.get("/projects")
async def get_projects_report(
    department: Optional[str] = None,
    academic_year: Optional[str] = None,
    stage: Optional[str] = None,
    current_user: UserResponse = Depends(get_current_user)
):
    projects_coll = get_collection("projects")
    teams_coll = get_collection("teams")
    reviews_coll = get_collection("reviews")

    role = current_user.role.value if hasattr(current_user.role, 'value') else str(current_user.role)
    dept = department or current_user.department

    query = {}
    if role not in ["SUPER_ADMIN"]:
        query["$or"] = [{"department": dept}, {"department_code": current_user.department_code}]
    if academic_year:
        query["academic_year"] = academic_year
    if stage and stage != "ALL":
        query["current_stage"] = stage

    projects = await projects_coll.find(query).sort("project_id", 1).to_list(500)

    from app.api.projects import compute_dynamic_project_metrics

    records = []
    for p in projects:
        p_code = p.get("project_id", p.get("_id"))
        score, cat, comp = await compute_dynamic_project_metrics(p_code, p)
        
        team = await teams_coll.find_one({"project_id": p_code})
        members = team.get("members", []) if team else []
        leader = next((m.get("student_name") for m in members if m.get("role") == "Team Leader"), members[0].get("student_name") if members else "Unassigned")
        
        # Latest review
        p_revs = await reviews_coll.find({"project_id": p_code, "overall_marks": {"$ne": None}}).sort("review_stage", -1).to_list(10)
        latest_rev = p_revs[0] if p_revs else None

        records.append({
            "project_id": p_code,
            "title": p.get("title", ""),
            "domain": p.get("domain", ""),
            "sub_domain": p.get("sub_domain") or "General",
            "department": p.get("department", "CSE"),
            "section": p.get("section", "A"),
            "academic_year": p.get("academic_year", "2025-2026"),
            "semester": p.get("semester", 8),
            "guide_name": p.get("guide_name") or "Unassigned",
            "coordinator_name": p.get("coordinator_name") or "Unassigned Coordinator",
            "hod_name": p.get("hod_name") or "Unassigned HOD",
            "class_advisor_name": p.get("class_advisor_name") or "Unassigned Advisor",
            "class_advisor_acknowledged": p.get("class_advisor_acknowledged", False),
            "team_name": team.get("name") if team else "Project Team",
            "team_size": len(members),
            "team_leader": leader,
            "status": p.get("status", "In Progress"),
            "current_stage": p.get("current_stage", "Review 0"),
            "review_0_approved": p.get("review_0_approved", False),
            "health_score": score,
            "health_category": cat,
            "completion_percentage": comp,
            "latest_review_score": latest_rev.get("overall_marks") if latest_rev else None,
            "latest_review_rating": latest_rev.get("rating") if latest_rev else None,
            "created_at": str(p.get("created_at", ""))
        })

    return records

@router.get("/faculty-workload")
async def get_faculty_workload_report(
    department: Optional[str] = None,
    current_user: UserResponse = Depends(get_current_user)
):
    users_coll = get_collection("users")
    projects_coll = get_collection("projects")
    subs_coll = get_collection("submissions")
    
    dept = department or current_user.department
    query = {"role": "PROJECT_GUIDE"}
    if current_user.role not in ["SUPER_ADMIN"]:
        query["$or"] = [{"department": dept}, {"department_code": current_user.department_code}]

    guides = await users_coll.find(query).sort("full_name", 1).to_list(100)

    from app.api.projects import compute_dynamic_project_metrics

    workload = []
    for g in guides:
        g_id = str(g.get("_id") or g.get("id"))
        max_cap = int(g.get("max_guide_capacity", 6))
        
        g_projs = await projects_coll.find({"guide_id": {"$in": [g_id, str(g_id)]}}).to_list(50)
        curr_assigned = len(g_projs)
        avail = max(0, max_cap - curr_assigned)

        healthy = 0
        at_risk = 0
        total_score = 0.0

        for p in g_projs:
            p_code = p.get("project_id", p.get("_id"))
            score, cat, comp = await compute_dynamic_project_metrics(p_code, p)
            total_score += score
            if cat == "HEALTHY":
                healthy += 1
            elif cat == "AT RISK":
                at_risk += 1

        avg_health = round(total_score / curr_assigned, 1) if curr_assigned > 0 else 0.0

        p_codes = [p.get("project_id", p.get("_id")) for p in g_projs]
        pending_subs = await subs_coll.count_documents({
            "project_id": {"$in": p_codes},
            "status": {"$in": ["Submitted", "Under Review"]}
        })

        workload.append({
            "guide_id": g_id,
            "full_name": g.get("full_name"),
            "email": g.get("email"),
            "department": g.get("department", "CSE"),
            "designation": g.get("designation") or "Assistant Professor",
            "max_capacity": max_cap,
            "assigned_projects_count": curr_assigned,
            "available_slots": avail,
            "healthy_projects": healthy,
            "at_risk_projects": at_risk,
            "average_project_health": avg_health,
            "pending_submissions_count": pending_subs
        })

    return workload

@router.get("/export/csv")
async def export_reports_csv(
    report_type: str = Query("projects", enum=["projects", "faculty", "reviews"]),
    department: Optional[str] = None,
    academic_year: Optional[str] = None,
    current_user: UserResponse = Depends(get_current_user)
):
    output = io.StringIO()
    writer = csv.writer(output)

    if report_type == "projects":
        projs = await get_projects_report(department=department, academic_year=academic_year, stage=None, current_user=current_user)
        writer.writerow([
            "Project ID", "Title", "Domain", "Sub-Domain", "Department", "Section",
            "Academic Year", "Guide Name", "Team Leader", "Team Size", "Current Stage",
            "Review 0 Approved", "Health Score", "Health Category", "Completion %", "Latest Score"
        ])
        for p in projs:
            writer.writerow([
                p["project_id"], p["title"], p["domain"], p["sub_domain"], p["department"], p["section"],
                p["academic_year"], p["guide_name"], p["team_leader"], p["team_size"], p["current_stage"],
                "Yes" if p["review_0_approved"] else "No", p["health_score"], p["health_category"],
                f"{p['completion_percentage']}%", p["latest_review_score"] or "N/A"
            ])
        filename = f"ProjectPulse_Projects_Report_{datetime.now().strftime('%Y%m%d')}.csv"

    elif report_type == "faculty":
        workload = await get_faculty_workload_report(department=department, current_user=current_user)
        writer.writerow([
            "Faculty Name", "Email", "Department", "Designation", "Max Capacity",
            "Assigned Projects", "Available Slots", "Healthy Projects", "At Risk Projects",
            "Average Health Score", "Pending Submissions"
        ])
        for w in workload:
            writer.writerow([
                w["full_name"], w["email"], w["department"], w["designation"], w["max_capacity"],
                w["assigned_projects_count"], w["available_slots"], w["healthy_projects"], w["at_risk_projects"],
                w["average_project_health"], w["pending_submissions_count"]
            ])
        filename = f"ProjectPulse_Faculty_Workload_{datetime.now().strftime('%Y%m%d')}.csv"

    else:
        # Reviews report
        reviews_coll = get_collection("reviews")
        projects_coll = get_collection("projects")
        revs = await reviews_coll.find({}).sort([("project_id", 1), ("review_stage", 1)]).to_list(1000)
        p_map = {p.get("project_id", p.get("_id")): p.get("title") for p in await projects_coll.find({}).to_list(500)}

        writer.writerow([
            "Review ID", "Project ID", "Project Title", "Review Type", "Stage",
            "Scheduled Date", "Venue", "Status", "Overall Score", "Rating", "Decision"
        ])
        for r in revs:
            writer.writerow([
                str(r.get("_id")), r.get("project_id"), p_map.get(r.get("project_id"), ""),
                r.get("review_type"), r.get("review_stage"), r.get("scheduled_date"),
                r.get("venue"), r.get("status"), r.get("overall_marks") or "N/A",
                r.get("rating") or "N/A", r.get("decision") or "N/A"
            ])
        filename = f"ProjectPulse_Reviews_Report_{datetime.now().strftime('%Y%m%d')}.csv"

    output.seek(0)
    return Response(
        content=output.getvalue(),
        media_type="text/csv",
        headers={"Content-Disposition": f"attachment; filename={filename}"}
    )
