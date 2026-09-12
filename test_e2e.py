import httpx
import json

def test_api():
    base = "http://127.0.0.1:8000/api/v1"
    
    # 1. Login Coordinator
    r = httpx.post(f"{base}/auth/login", json={"email": "coordinator@pulse.edu", "password": "Pulse@123"})
    print("1. Coordinator Login:", r.status_code)
    assert r.status_code == 200, f"Login failed: {r.text}"
    coord_token = r.json()["access_token"]
    coord_headers = {"Authorization": f"Bearer {coord_token}"}
    
    # 2. Coordinator Overview
    r = httpx.get(f"{base}/analytics/coordinator-overview", headers=coord_headers)
    print("2. Coordinator Overview:", r.status_code, "Total projects:", r.json()["total_projects"])
    assert r.status_code == 200

    # 3. List Projects
    r = httpx.get(f"{base}/projects/", headers=coord_headers)
    print("3. Projects count:", len(r.json()))
    assert len(r.json()) > 0
    p1 = r.json()[0]["project_id"]

    # 4. Get Project Health
    r = httpx.get(f"{base}/health/project/{p1}", headers=coord_headers)
    print(f"4. Project {p1} Health Score:", r.json()["score"], f"({r.json()['category']})")
    assert r.status_code == 200

    # 5. Get Student Contributions
    r = httpx.get(f"{base}/contributions/project/{p1}", headers=coord_headers)
    print(f"5. Project {p1} Team size:", r.json()["team_size"], "Students evaluated:", len(r.json()["students"]))
    assert r.status_code == 200

    # 6. Student Login
    r = httpx.post(f"{base}/auth/login", json={"email": "aarav.patel@student.pulse.edu", "password": "Pulse@123"})
    print("6. Student Login:", r.status_code, "Student:", r.json()["user"]["full_name"])
    assert r.status_code == 200
    stud_token = r.json()["access_token"]
    stud_headers = {"Authorization": f"Bearer {stud_token}"}

    # 7. Student Overview
    r = httpx.get(f"{base}/analytics/student-overview", headers=stud_headers)
    print("7. Student Overview:", r.status_code, "Has project:", r.json()["has_project"])
    assert r.status_code == 200

    # 8. Frontend Verification
    r_fe = httpx.get("http://localhost:5173/")
    print("8. Frontend Server HTTP Status:", r_fe.status_code)
    assert r_fe.status_code == 200
    assert "ProjectPulse" in r_fe.text

    print("\nALL END-TO-END BACKEND & FRONTEND TESTS PASSED PERFECTLY (100%)!\n")


if __name__ == "__main__":
    test_api()
