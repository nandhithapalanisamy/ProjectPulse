import pytest
from app.ai.health_engine import health_engine
from app.ai.contribution_engine import contribution_engine
from app.schemas.health import HealthCategory, ContributionLevel
from app.auth.jwt import verify_password, get_password_hash, create_access_token, decode_access_token

def test_password_hashing():
    pwd = "TestPassword@2026"
    h = get_password_hash(pwd)
    assert verify_password(pwd, h) is True
    assert verify_password("WrongPassword", h) is False

def test_jwt_token_generation():
    payload = {"sub": "usr-123", "role": "STUDENT", "email": "test@pulse.edu"}
    token = create_access_token(payload)
    decoded = decode_access_token(token)
    assert decoded is not None
    assert decoded["sub"] == "usr-123"
    assert decoded["role"] == "STUDENT"

def test_ai_health_engine_healthy():
    health = health_engine.calculate_health(
        project_id="PRJ-TEST-1",
        milestones=[{"status": "Approved", "completion_percentage": 100.0}],
        tasks=[{"status": "COMPLETED"}],
        submissions=[{"is_late": False}],
        reviews=[{"status": "Completed", "overall_marks": 90.0}],
        git_data={"connected": True, "commit_count": 30, "days_since_last_commit": 1, "pull_requests_count": 5},
        feedbacks=[{"score": 90.0}]
    )
    assert health.score >= 75.0
    assert health.category == HealthCategory.HEALTHY
    assert len(health.reasons_why) > 0
    assert len(health.recommended_actions) > 0

def test_ai_health_engine_at_risk_explanation():
    health = health_engine.calculate_health(
        project_id="PRJ-TEST-2",
        milestones=[{"status": "Delayed", "completion_percentage": 20.0, "due_date": "2025-01-01"}],
        tasks=[{"status": "OVERDUE"}, {"status": "TODO"}],
        submissions=[{"is_late": True}],
        reviews=[{"status": "Completed", "overall_marks": 40.0}],
        git_data={"connected": True, "commit_count": 2, "days_since_last_commit": 20, "pull_requests_count": 0},
        feedbacks=[{"score": 35.0}]
    )
    assert health.score < 50.0
    assert health.category == HealthCategory.AT_RISK
    # Verify explainable bullet points exist
    assert any("delayed" in r.lower() or "overdue" in r.lower() for r in health.reasons_why)
    assert any("repository" in r.lower() or "inactive" in r.lower() or "commit" in r.lower() for r in health.reasons_why)

def test_student_contribution_engine():
    members = [
        {"student_id": "s1", "student_name": "Student One", "role": "Team Leader"},
        {"student_id": "s2", "student_name": "Student Two", "role": "Developer"}
    ]
    tasks = [
        {"assigned_student_id": "s1", "status": "COMPLETED"},
        {"assigned_student_id": "s1", "status": "COMPLETED"},
        {"assigned_student_id": "s2", "status": "TODO"}
    ]
    submissions = [{"submitted_by": "s1"}]
    reviews = [{"student_evaluations": [{"student_id": "s1", "marks": 90.0, "attendance": True}]}]
    git_data = {
        "contributors": {
            "s1": {"commits": 15, "prs": 3, "issues": 2, "last_commit_days_ago": 1},
            "s2": {"commits": 0, "prs": 0, "issues": 0, "last_commit_days_ago": 99}
        }
    }
    analysis = contribution_engine.analyze_team_contributions("PRJ-TEST", members, tasks, submissions, reviews, git_data)
    assert len(analysis.students) == 2
    assert analysis.students[0].indicator == ContributionLevel.HIGH
    assert analysis.students[1].indicator in [ContributionLevel.LOW, ContributionLevel.MODERATE]
    # Check assistive principle: never accuses, provides constructive wording
    assert "penalize" in analysis.disclaimer.lower()
    assert "faculty review" in analysis.students[1].assistive_note.lower()
