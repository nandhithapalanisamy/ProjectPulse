import pytest
from fastapi.testclient import TestClient
from app.main import app

@pytest.fixture(scope="module")
def client():
    with TestClient(app) as c:
        yield c

def test_signup_student_success(client):
    res = client.post("/api/v1/auth/register", json={
        "full_name": "Test Student 2026",
        "email": "student.test2026@pulse.edu",
        "password": "Password@123",
        "confirm_password": "Password@123",
        "role": "STUDENT",
        "department": "Computer Science & Engineering",
        "roll_number": "CS2026-999"
    })
    assert res.status_code == 201
    data = res.json()
    assert data["email"] == "student.test2026@pulse.edu"
    assert data["role"] == "STUDENT"
    assert data["full_name"] == "Test Student 2026"

def test_signup_privileged_role_without_passkey_fails(client):
    res = client.post("/api/v1/auth/register", json={
        "full_name": "Test Guide",
        "email": "guide.test@pulse.edu",
        "password": "Password@123",
        "confirm_password": "Password@123",
        "role": "PROJECT_GUIDE",
        "department": "Computer Science & Engineering"
    })
    assert res.status_code == 403
    assert "passkey is required" in res.json()["detail"].lower()

def test_signup_privileged_role_with_invalid_passkey_fails(client):
    res = client.post("/api/v1/auth/register", json={
        "full_name": "Test Guide",
        "email": "guide.test2@pulse.edu",
        "password": "Password@123",
        "confirm_password": "Password@123",
        "role": "PROJECT_GUIDE",
        "auth_key": "WRONG-KEY-XYZ",
        "department": "Computer Science & Engineering"
    })
    assert res.status_code == 403
    assert "invalid" in res.json()["detail"].lower()

def test_signup_privileged_role_with_valid_passkey_success(client):
    res = client.post("/api/v1/auth/register", json={
        "full_name": "Dr. Valid Faculty",
        "email": "faculty.valid@pulse.edu",
        "password": "Password@123",
        "confirm_password": "Password@123",
        "role": "PROJECT_GUIDE",
        "auth_key": "PULSE2026",
        "department": "Computer Science & Engineering",
        "designation": "Associate Professor"
    })
    assert res.status_code == 201
    data = res.json()
    assert data["role"] == "PROJECT_GUIDE"

def test_signup_coordinator_with_admin_passkey_success(client):
    res = client.post("/api/v1/auth/register", json={
        "full_name": "Prof. Coordinator New",
        "email": "coord.new@pulse.edu",
        "password": "Password@123",
        "confirm_password": "Password@123",
        "role": "COORDINATOR",
        "auth_key": "CSE-ADMIN-KEY",
        "department": "Computer Science & Engineering"
    })
    assert res.status_code == 201
    assert res.json()["role"] == "COORDINATOR"

def test_signup_duplicate_email_fails(client):
    res = client.post("/api/v1/auth/register", json={
        "full_name": "Duplicate Student",
        "email": "student.test2026@pulse.edu",
        "password": "Password@123",
        "confirm_password": "Password@123",
        "role": "STUDENT"
    })
    assert res.status_code == 400
    assert "already exists" in res.json()["detail"].lower()

def test_signup_password_mismatch_fails(client):
    res = client.post("/api/v1/auth/register", json={
        "full_name": "Mismatch Student",
        "email": "mismatch@pulse.edu",
        "password": "Password@123",
        "confirm_password": "DifferentPassword@123",
        "role": "STUDENT"
    })
    assert res.status_code == 400
    assert "match" in res.json()["detail"].lower()

def test_login_flow(client):
    res = client.post("/api/v1/auth/login", data={
        "username": "coordinator@pulse.edu",
        "password": "Pulse@123"
    })
    assert res.status_code == 200
    data = res.json()
    assert "access_token" in data
    assert data["user"]["role"] == "COORDINATOR"

def test_academic_review_0_to_6_lifecycle(client):
    # 1. Login as coordinator
    login_coord = client.post("/api/v1/auth/login", data={
        "username": "coordinator@pulse.edu",
        "password": "Pulse@123"
    }).json()
    coord_token = login_coord["access_token"]
    coord_headers = {"Authorization": f"Bearer {coord_token}"}

    # 2. Login as student (seeded student)
    login_stud = client.post("/api/v1/auth/login", data={
        "username": "aarav.patel@student.pulse.edu",
        "password": "Pulse@123"
    }).json()
    stud_token = login_stud["access_token"]
    stud_headers = {"Authorization": f"Bearer {stud_token}"}

    # 3. Fetch project PRJ-2026-001
    prj_res = client.get("/api/v1/projects/PRJ-2026-001", headers=stud_headers)
    assert prj_res.status_code == 200
    prj_data = prj_res.json()
    assert "health_score" in prj_data
    assert "completion_percentage" in prj_data

    # 4. Fetch reviews for this project
    revs_res = client.get("/api/v1/reviews/project/PRJ-2026-001", headers=stud_headers)
    assert revs_res.status_code == 200
    reviews = revs_res.json()
    assert len(reviews) >= 7  # Review 0 to Review 6 exist!

    r0 = next(r for r in reviews if r.get("review_stage") == 0 or "0" in str(r.get("review_type")))
    assert r0 is not None

    # 5. Student submits Review 0 proposal
    submit_res = client.put(f"/api/v1/reviews/{r0['id']}/submit", json={
        "submission_details": {
            "project_title": "AI Autonomous Drone Navigation System",
            "problem_statement": "Urban GPS denial scenarios degrade UAV precision.",
            "proposed_solution": "Visual-inertial odometry paired with onboard deep reinforcement learning.",
            "objectives": ["Real-time edge inference", "99.2% obstacle evasion accuracy"],
            "initial_technology_stack": ["ROS2", "PyTorch", "C++", "PX4", "Gazebo"],
            "expected_outcome": "Working prototype flight platform with benchmark dataset."
        }
    }, headers=stud_headers)
    assert submit_res.status_code == 200
    updated_r0 = submit_res.json()
    assert updated_r0["status"] == "Submitted"

    # 6. Coordinator approves Review 0
    approval_res = client.put(f"/api/v1/reviews/{r0['id']}/coordinator-approval", json={
        "decision": "APPROVE",
        "comments": "Title and scope are well formulated. Approved to proceed to Review 1."
    }, headers=coord_headers)
    assert approval_res.status_code == 200
    approved_r0 = approval_res.json()
    assert approved_r0["status"] == "Approved"
    assert approved_r0["coordinator_approval_status"] == "APPROVED"

    # Verify project review_0_approved is True
    check_prj = client.get("/api/v1/projects/PRJ-2026-001", headers=stud_headers).json()
    assert check_prj["review_0_approved"] is True

    # 7. Login as Guide and evaluate Review 1
    login_guide = client.post("/api/v1/auth/login", data={
        "username": "guide.sharma@pulse.edu",
        "password": "Pulse@123"
    }).json()
    guide_headers = {"Authorization": f"Bearer {login_guide['access_token']}"}

    revs_after = client.get("/api/v1/reviews/project/PRJ-2026-001", headers=guide_headers).json()
    r1 = next(r for r in revs_after if r.get("review_stage") == 1 or "1" in str(r.get("review_type")))

    eval_res = client.put(f"/api/v1/reviews/{r1['id']}/evaluate", json={
        "status": "Completed",
        "scoring_breakdown": [
            {"name": "Technical Progress", "max_marks": 20.0, "awarded_marks": 18.0},
            {"name": "Documentation", "max_marks": 20.0, "awarded_marks": 17.5},
            {"name": "Implementation", "max_marks": 20.0, "awarded_marks": 19.0},
            {"name": "Testing", "max_marks": 20.0, "awarded_marks": 16.5},
            {"name": "Student Contribution", "max_marks": 20.0, "awarded_marks": 18.0}
        ],
        "rating": "EXCELLENT",
        "completed_items": [
            "Literature survey completed with 18 IEEE citations",
            "System requirement specification signed off"
        ],
        "needs_improvement": [
            "Hardware sensor calibration latency needs profiling"
        ],
        "strengths": [
            "Exceptional depth in related work comparative analysis",
            "Clear architectural diagrams"
        ],
        "weaknesses": [
            "Inadequate thermal dissipation testing"
        ],
        "required_improvements": [
            "1. Benchmark VIO drift against OptiTrack ground truth",
            "2. Add failsafe telemetry fallback"
        ],
        "reviewer_comments": "Superb preparation and solid methodology. Recommended for Review 2.",
        "next_action": "Proceed with sensor fusion and pipeline integration.",
        "next_review_date": "2026-10-15T10:00:00Z",
        "student_evaluations": [
            {
                "student_id": "usr-stud-01",
                "student_name": "Aarav Patel",
                "marks": 90.0,
                "attendance": True,
                "individual_feedback": "Strong presentation and grasp of SLAM math."
            }
        ]
    }, headers=guide_headers)
    assert eval_res.status_code == 200
    eval_data = eval_res.json()
    assert eval_data["overall_marks"] == 89.0
    assert eval_data["rating"] == "EXCELLENT"
    assert eval_data["status"] == "Completed"

    # 8. Edit review date/venue
    update_res = client.put(f"/api/v1/reviews/{r1['id']}", json={
        "venue": "Academic Senate Conference Hall 204",
        "panel_members": ["Dr. K. Sharma", "Dr. P. Venkatesh", "Prof. S. Rangan"],
        "notes": "Bring physical flight controller board for inspection."
    }, headers=coord_headers)
    assert update_res.status_code == 200
    assert update_res.json()["venue"] == "Academic Senate Conference Hall 204"

    # 9. Verify project activity history timeline
    timeline_res = client.get("/api/v1/projects/PRJ-2026-001/timeline", headers=stud_headers)
    assert timeline_res.status_code == 200
    timeline = timeline_res.json()
    assert len(timeline) >= 2  # Has recorded review submission, approval, and evaluation

def test_department_guide_capacity_and_allocation(client):
    # 1. Fetch AIML guides list
    res = client.get("/api/v1/departments/AIML/guides")
    assert res.status_code == 200
    guides = res.json()
    assert len(guides) >= 1
    guide = guides[0]
    assert "available_slots" in guide
    assert "max_capacity" in guide
    assert "specialization" in guide

    # 2. Login as student
    stud_login = client.post("/api/v1/auth/login", data={
        "username": "aarav.patel@student.pulse.edu",
        "password": "Pulse@123"
    }).json()
    stud_headers = {"Authorization": f"Bearer {stud_login['access_token']}"}

    # 3. Attempt to allocate full guide (usr-guide-full) which has 0 available slots
    fail_res = client.post("/api/v1/projects/", json={
        "title": "Autonomous Distributed Computing Optimization",
        "description": "Distributed cloud orchestration testing capacity",
        "domain": "Cloud Infrastructure",
        "academic_year": "2025-2026",
        "semester": 8,
        "project_type": "Final Year Capstone",
        "start_date": "2026-02-01",
        "expected_completion_date": "2026-05-30",
        "guide_id": "usr-guide-full"
    }, headers=stud_headers)
    assert fail_res.status_code == 400
    assert "capacity" in fail_res.json()["detail"].lower() or "full" in fail_res.json()["detail"].lower()

def test_review_0_guide_evaluation_and_hod_validation(client):
    # 1. Student logs in and creates a new project
    stud_login = client.post("/api/v1/auth/login", data={
        "username": "diya.sen@student.pulse.edu",
        "password": "Pulse@123"
    }).json()
    stud_headers = {"Authorization": f"Bearer {stud_login['access_token']}"}

    create_res = client.post("/api/v1/projects/", json={
        "title": "Quantum Hybrid Neural Network for Drug Discovery",
        "description": "Variational quantum circuits applied to molecular dock prediction",
        "domain": "Quantum AI & Healthcare",
        "academic_year": "2025-2026",
        "semester": 8,
        "project_type": "Final Year Capstone",
        "start_date": "2026-02-01",
        "expected_completion_date": "2026-05-30",
        "guide_id": "usr-guide-01"
    }, headers=stud_headers)
    assert create_res.status_code == 201
    prj = create_res.json()
    p_id = prj["project_id"]

    # 2. Get reviews for this new project
    revs = client.get(f"/api/v1/reviews/project/{p_id}", headers=stud_headers).json()
    r0 = next(r for r in revs if r["review_stage"] == 0)
    r1 = next(r for r in revs if r["review_stage"] == 1)

    # Verify Review 1 is locked prior to Review 0 approval
    assert r1["is_locked"] is True
    assert "review 0" in r1["lock_reason"].lower()

    # 3. Student submits Review 0 proposal
    submit_res = client.put(f"/api/v1/reviews/{r0['id']}/submit", json={
        "submission_details": {
            "project_title": "Quantum Hybrid Neural Network for Drug Discovery",
            "problem_statement": "Screening large chemical space is NP-hard for classical compute.",
            "proposed_solution": "Pennylane variational quantum eigensolver hybrid architecture.",
            "objectives": ["Implement VQE", "Synthesize benchmark ligands"],
            "initial_technology_stack": ["Pennylane", "PyTorch", "Qiskit"]
        }
    }, headers=stud_headers)
    assert submit_res.status_code == 200

    # 4. Guide evaluates Review 0
    guide_login = client.post("/api/v1/auth/login", data={
        "username": "guide.sharma@pulse.edu",
        "password": "Pulse@123"
    }).json()
    guide_headers = {"Authorization": f"Bearer {guide_login['access_token']}"}

    guide_eval_res = client.put(f"/api/v1/reviews/{r0['id']}/guide-evaluate", json={
        "overall_score": 88.0,
        "rating": "EXCELLENT",
        "decision": "APPROVED",
        "strengths": ["High novelty in quantum gate mapping", "Solid math background"],
        "weaknesses": ["Noisy intermediate scale quantum simulation noise"],
        "improvement_areas": ["Benchmark against standard AlphaFold predictions"],
        "required_changes": ["Profile qubit depth vs fidelity"],
        "recommendation": "Strongly recommended for department approval.",
        "comments": "Very ambitious capstone topic with rigorous preliminary literature survey."
    }, headers=guide_headers)
    assert guide_eval_res.status_code == 200
    r0_data = guide_eval_res.json()
    assert r0_data["guide_decision"] == "APPROVED"
    assert r0_data["status"] == "Under Review"

    # 5. HOD of AIML logs in and validates Review 0
    hod_login = client.post("/api/v1/auth/login", data={
        "username": "hod.aiml@pulse.edu",
        "password": "Pulse@123"
    }).json()
    hod_headers = {"Authorization": f"Bearer {hod_login['access_token']}"}

    hod_res = client.put(f"/api/v1/reviews/{r0['id']}/hod-validation", json={
        "decision": "APPROVE",
        "comments": "Topic and guide endorsement approved. Proceed to Review 1."
    }, headers=hod_headers)
    assert hod_res.status_code == 200
    assert hod_res.json()["status"] == "Approved"

    # 6. Verify Review 1 is now unlocked
    revs_after = client.get(f"/api/v1/reviews/project/{p_id}", headers=stud_headers).json()
    r1_after = next(r for r in revs_after if r["review_stage"] == 1)
    assert r1_after["is_locked"] is False

    # 7. Check Digital Project Registration Sheet
    reg_sheet = client.get(f"/api/v1/projects/{p_id}/registration-sheet", headers=stud_headers)
    assert reg_sheet.status_code == 200
    sheet_data = reg_sheet.json()
    assert "project" in sheet_data
    assert "team" in sheet_data
    assert "department_details" in sheet_data

def test_scheduling_conflict_detection(client):
    login_stud = client.post("/api/v1/auth/login", data={
        "username": "aarav.patel@student.pulse.edu",
        "password": "Pulse@123"
    }).json()
    stud_token = login_stud["access_token"]
    stud_headers = {"Authorization": f"Bearer {stud_token}"}

    # Test conflict detection endpoint
    res = client.post("/api/v1/reviews/check-conflict", json={
        "scheduled_date": "2026-02-15T11:00:00Z",
        "scheduled_time": "11:00 AM",
        "panel_members": ["Dr. K. Sharma (Guide)", "Dr. Rajesh Verma (Coordinator)"]
    }, headers=stud_headers)
    assert res.status_code == 200
    data = res.json()
    # There's already a review on 2026-02-15 11:00 AM with Dr. K. Sharma
    assert data["conflict"] is True
    assert "conflict" in data["message"].lower()

def test_class_advisor_acknowledgment(client):
    # Class advisor logs in and acknowledges project PRJ-2026-001
    adv_login = client.post("/api/v1/auth/login", data={
        "username": "advisor.deepa@pulse.edu",
        "password": "Pulse@123"
    }).json()
    adv_headers = {"Authorization": f"Bearer {adv_login['access_token']}"}

    ack_res = client.put("/api/v1/projects/PRJ-2026-001/acknowledge", headers=adv_headers)
    assert ack_res.status_code == 200
    assert ack_res.json()["class_advisor_acknowledged"] is True

