import io
from datetime import datetime, timezone, timedelta
import pytest
from fastapi.testclient import TestClient
from app.main import app
from app.api.reviews import REVIEW_RUBRICS, rubric_for_stage
from app.schemas.team import TeamRole

@pytest.fixture
def client():
    with TestClient(app) as test_client:
        yield test_client

def test_rubrics_structure_all_seven_stages():
    """Verify Review 0 to Review 6 exist and all sum to exactly 100 marks."""
    assert len(REVIEW_RUBRICS) == 7
    for stage, criteria in REVIEW_RUBRICS.items():
        total_max = sum(max_marks for _, max_marks in criteria)
        assert total_max == 100.0, f"Stage {stage} criteria do not sum to 100: {total_max}"

def test_full_individual_evaluations_and_5_day_lock_and_corrections(client):
    # 1. Login as coordinator and student
    coord_login = client.post("/api/v1/auth/login", data={"username": "coordinator@pulse.edu", "password": "Pulse@123"}).json()
    coord_headers = {"Authorization": f"Bearer {coord_login['access_token']}"}

    stud_login = client.post("/api/v1/auth/login", data={"username": "aarav.patel@student.pulse.edu", "password": "Pulse@123"}).json()
    stud_headers = {"Authorization": f"Bearer {stud_login['access_token']}"}

    guide_login = client.post("/api/v1/auth/login", data={"username": "guide.sharma@pulse.edu", "password": "Pulse@123"}).json()
    guide_headers = {"Authorization": f"Bearer {guide_login['access_token']}"}

    # 2. Get project reviews
    p_code = "PRJ-2026-001"
    revs = client.get(f"/api/v1/reviews/project/{p_code}", headers=stud_headers).json()
    assert len(revs) == 7

    # Stage 0 is approved, Stage 1 is completed. Stage 2 is scheduled and unlocked.
    r2 = next(r for r in revs if r["review_stage"] == 2)
    assert r2["is_locked"] is False
    assert r2["previous_review"] is not None
    assert r2["previous_review"]["review_stage"] == 1

    # Verify Stage 3 is locked until Stage 2 is completed
    r3 = next(r for r in revs if r["review_stage"] == 3)
    assert r3["is_locked"] is True

    # 3. Guide evaluates Stage 2 with individual evaluations for each active student
    team = client.get(f"/api/v1/teams/{p_code}", headers=stud_headers).json()
    active_students = [m for m in team["members"] if not m.get("is_former")]
    assert len(active_students) >= 2

    # Prepare individual evaluations matching Review 2 rubric exactly (summing to 100 max)
    stage2_rubric = REVIEW_RUBRICS[2]
    ind_evals = []
    for s in active_students:
        s_criteria = []
        for name, max_m in stage2_rubric:
            s_criteria.append({
                "name": name,
                "max_marks": max_m,
                "awarded_marks": round(max_m * 0.8, 1) # 80%
            })
        ind_evals.append({
            "student_id": s["student_id"],
            "student_name": s["student_name"],
            "criteria": s_criteria,
            "feedback": f"Great progress on architecture by {s['student_name']}",
            "strengths": ["Clear design"],
            "improvement_areas": ["Refine DB queries"],
            "cutoff": 50.0
        })

    eval_res = client.put(f"/api/v1/reviews/{r2['id']}/evaluate", json={
        "status": "Completed",
        "cutoff": 50.0,
        "reviewer_comments": "Review 2 completed successfully.",
        "individual_evaluations": ind_evals
    }, headers=guide_headers)
    assert eval_res.status_code == 200
    r2_updated = eval_res.json()
    assert r2_updated["status"] == "Completed"
    assert r2_updated["completed_at"] is not None
    assert r2_updated["edit_deadline"] is not None
    assert len(r2_updated["individual_evaluations"]) == len(active_students)
    for ev in r2_updated["individual_evaluations"]:
        assert ev["total_score"] == 80.0
        assert ev["passed"] is True

    # 4. Sequential unlocking: Stage 3 should now be unlocked!
    revs_after = client.get(f"/api/v1/reviews/project/{p_code}", headers=stud_headers).json()
    r3_after = next(r for r in revs_after if r["review_stage"] == 3)
    assert r3_after["is_locked"] is False
    assert r3_after["previous_review"]["review_stage"] == 2
    assert r3_after["previous_review"]["score"] == 80.0

    # 5. Test Cutoff Configuration
    cutoff_res = client.put(f"/api/v1/reviews/{r2['id']}/cutoff", json={"cutoff": 85.0}, headers=coord_headers)
    assert cutoff_res.status_code == 200
    r2_cutoff = cutoff_res.json()
    assert r2_cutoff["cutoff"] == 85.0
    # Since total score is 80.0 and cutoff is 85.0, passed should be False!
    assert r2_cutoff["individual_evaluations"][0]["passed"] is False

    # Reset cutoff to 50
    client.put(f"/api/v1/reviews/{r2['id']}/cutoff", json={"cutoff": 50.0}, headers=coord_headers)

    # 6. Test PDF download permissions
    # Student can download own completed review PDF
    stud_pdf = client.get(f"/api/v1/reviews/{r2['id']}/pdf", headers=stud_headers)
    assert stud_pdf.status_code == 200
    assert stud_pdf.headers["content-type"] == "application/pdf"
    assert len(stud_pdf.content) > 1000

    # Guide can download assigned project review PDF
    guide_pdf = client.get(f"/api/v1/reviews/{r2['id']}/pdf", headers=guide_headers)
    assert guide_pdf.status_code == 200

    # Coordinator can download
    coord_pdf = client.get(f"/api/v1/reviews/{r2['id']}/pdf", headers=coord_headers)
    assert coord_pdf.status_code == 200

    # 7. Test Score Correction Request Workflow
    first_student = active_students[0]
    corr_req = client.post(f"/api/v1/reviews/{r2['id']}/corrections", json={
        "student_id": first_student["student_id"],
        "requested_new_score": 92.0,
        "reason": "Outstanding prototype demo was not fully accounted for during rubric entry."
    }, headers=guide_headers)
    assert corr_req.status_code == 200
    corr_data = corr_req.json()
    assert corr_data["status"] == "PENDING"
    assert corr_data["requested_new_score"] == 92.0
    corr_id = corr_data["id"]

    # List corrections for review
    corrs_list = client.get(f"/api/v1/reviews/{r2['id']}/corrections", headers=coord_headers).json()
    assert any(c["id"] == corr_id for c in corrs_list)

    # Coordinator approves the correction
    decide_res = client.put(f"/api/v1/reviews/{r2['id']}/corrections/{corr_id}", json={
        "decision": "APPROVED",
        "remarks": "Verified prototype demonstration records. Correction granted."
    }, headers=coord_headers)
    assert decide_res.status_code == 200
    assert decide_res.json()["status"] == "APPROVED"

    # Verify review student evaluation was updated to 92.0!
    r2_check = client.get(f"/api/v1/reviews/{r2['id']}", headers=stud_headers).json()
    stud_eval = next(ev for ev in r2_check["individual_evaluations"] if ev["student_id"] == first_student["student_id"])
    assert stud_eval["total_score"] == 92.0

    # 8. Test Review History
    hist_res = client.get(f"/api/v1/reviews/{r2['id']}/history", headers=coord_headers)
    assert hist_res.status_code == 200
    history = hist_res.json()
    assert len(history) >= 2  # Has review_completion and correction entries

def test_team_crud_and_guide_replacement(client):
    coord_login = client.post("/api/v1/auth/login", data={"username": "coordinator@pulse.edu", "password": "Pulse@123"}).json()
    coord_headers = {"Authorization": f"Bearer {coord_login['access_token']}"}

    p_code = "PRJ-2026-001"
    team_before = client.get(f"/api/v1/teams/{p_code}", headers=coord_headers).json()
    initial_active = [m for m in team_before["members"] if not m.get("is_former")]
    assert len(initial_active) >= 2

    # Verify initial leader
    initial_leader = next((m for m in initial_active if m["role"] == TeamRole.LEADER.value), None)
    assert initial_leader is not None

    # 1. Change Team Leader
    target_member = next(m for m in initial_active if m["student_id"] != initial_leader["student_id"])
    change_leader_res = client.put(f"/api/v1/teams/{p_code}/leader", json={
        "student_id": target_member["student_id"],
        "reason": "Leadership rotated for term 2"
    }, headers=coord_headers)
    assert change_leader_res.status_code == 200
    team_after_leader = change_leader_res.json()
    
    # Verify exactly one active leader
    active_now = [m for m in team_after_leader["members"] if not m.get("is_former")]
    leaders = [m for m in active_now if m["role"] == TeamRole.LEADER.value]
    assert len(leaders) == 1
    assert leaders[0]["student_id"] == target_member["student_id"]

    # 2. Replace Team Member (Student A -> Former Member, Student D -> Active Member)
    # Fetch an available student user who is not in the team
    all_students = client.get("/api/v1/users/?role=STUDENT", headers=coord_headers).json()
    team_student_ids = {m["student_id"] for m in team_after_leader["members"]}
    replacement_candidate = next(s for s in all_students if s["id"] not in team_student_ids and s.get("_id") not in team_student_ids)

    member_to_replace = active_now[0]
    replace_res = client.put(f"/api/v1/teams/{p_code}/members/{member_to_replace['student_id']}/replace", json={
        "replacement_student_id": replacement_candidate["id"],
        "role": TeamRole.DEVELOPER.value,
        "reason": "Student relocated to another project stream"
    }, headers=coord_headers)
    assert replace_res.status_code == 200
    team_after_replace = replace_res.json()

    # Verify old member is marked as former (NOT deleted!)
    old_member_record = next(m for m in team_after_replace["members"] if m["student_id"] == member_to_replace["student_id"])
    assert old_member_record["is_former"] is True
    assert old_member_record["removed_at"] is not None
    assert old_member_record["replaced_by"] == str(replacement_candidate["id"])

    # Verify new member is active
    new_member_record = next(m for m in team_after_replace["members"] if m["student_id"] == replacement_candidate["id"])
    assert new_member_record["is_former"] is False

    # 3. Verify Team History
    team_hist = client.get(f"/api/v1/teams/{p_code}/history", headers=coord_headers).json()
    assert len(team_hist) >= 2

    # 4. Guide Replacement
    # Find available guide
    guides = client.get("/api/v1/users/?role=PROJECT_GUIDE", headers=coord_headers).json()
    current_prj = client.get(f"/api/v1/projects/{p_code}", headers=coord_headers).json()
    new_guide_candidate = next(g for g in guides if g["id"] != current_prj.get("guide_id") and g.get("_id") != current_prj.get("guide_id"))

    guide_rep_res = client.put(f"/api/v1/projects/{p_code}/guide", json={
        "new_guide_id": new_guide_candidate["id"],
        "reason": "Faculty research sabbatical leave reallocation"
    }, headers=coord_headers)
    assert guide_rep_res.status_code == 200
    updated_project = guide_rep_res.json()
    assert updated_project["guide_id"] == new_guide_candidate["id"]

    # Verify Guide History
    guide_hist = client.get(f"/api/v1/projects/{p_code}/guide-history", headers=coord_headers).json()
    assert len(guide_hist) >= 1
    assert guide_hist[0]["new_guide"]["guide_id"] == new_guide_candidate["id"]
