import os
import sys
import tempfile

# Use an isolated temporary SQLite database for automated verification
TEMP_DB = os.path.join(tempfile.gettempdir(), "careercompass_test.db")
if os.path.exists(TEMP_DB):
    os.remove(TEMP_DB)
os.environ["DATABASE_PATH"] = TEMP_DB

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from app import create_app


def run_all_tests():
    app = create_app()
    app.config["TESTING"] = True
    client = app.test_client()

    # 1. Dashboard opens directly & 2. No login pages exist
    for path in ["/", "/students", "/career", "/skill-gap", "/roadmaps", "/resume", "/interviews", "/reports"]:
        res = client.get(path)
        assert res.status_code == 200, f"GET {path} failed with {res.status_code}"
    for auth_path in ["/login", "/register", "/signup"]:
        assert client.get(auth_path).status_code == 404, f"{auth_path} should not exist"

    # 3. Student creation, 4. editing, 5. deletion, 6. search
    create_res = client.post("/api/students", json={
        "name": "Test Student",
        "email": "test.student@college.edu",
        "phone": "9998887776",
        "college_name": "Test Engineering College",
        "department": "Computer Science",
        "degree": "B.Tech CS",
        "graduation_year": 2027,
        "cgpa": 8.6,
        "technical_skills": "Python, SQL, Flask",
        "soft_skills": "Communication, Teamwork",
        "projects": "AI Chatbot",
        "certifications": "Python Bootcamp",
        "career_interests": "Backend & AI",
        "preferred_job_role": "Python Developer",
    })
    assert create_res.status_code == 201, create_res.get_json()
    sid = create_res.get_json()["id"]

    search_res = client.get("/api/students?search=Test+Student")
    assert len(search_res.get_json()["students"]) == 1

    edit_res = client.put(f"/api/students/{sid}", json={
        "name": "Test Student Updated",
        "email": "test.student@college.edu",
        "phone": "9998887776",
        "college_name": "Test Engineering College",
        "department": "Computer Science",
        "degree": "B.Tech CS",
        "graduation_year": 2027,
        "cgpa": 8.9,
        "technical_skills": "Python, SQL, Flask, Git",
        "soft_skills": "Communication",
        "projects": "AI Chatbot",
        "certifications": "Python Bootcamp",
        "career_interests": "Backend & AI",
        "preferred_job_role": "Python Developer",
    })
    assert edit_res.status_code == 200

    # 7. Career Analysis Agent
    ca_res = client.post("/api/career/analyze", json={"student_id": sid})
    assert ca_res.status_code == 200 and len(ca_res.get_json()["recommendations"]) > 0

    # 8. Skill Gap Analysis Agent
    sg_res = client.post("/api/skill-gap/analyze", json={"student_id": sid, "target_role": "Python Developer"})
    assert sg_res.status_code == 200 and "score_basis" in sg_res.get_json()["analysis"]

    # 9. Learning Roadmap Agent + Task Toggle + PDF
    rm_res = client.post("/api/roadmaps/generate", json={"student_id": sid, "target_role": "Python Developer", "duration_days": 30})
    assert rm_res.status_code == 201
    rm_id = rm_res.get_json()["roadmap_id"]
    rm_list = client.get(f"/api/roadmaps?student_id={sid}").get_json()["roadmaps"]
    task_id = rm_list[0]["tasks"][0]["id"]
    assert client.post(f"/api/roadmaps/tasks/{task_id}/toggle").status_code == 200
    assert client.get(f"/api/roadmaps/{rm_id}/pdf").status_code == 200

    # 10. Resume Builder Agent + 11. PDF generation
    res_build = client.post("/api/resume/generate", json={"student_id": sid, "target_role": "Python Developer"})
    assert res_build.status_code == 201
    resume_id = res_build.get_json()["resume_id"]
    pdf_res = client.get(f"/api/resume/{resume_id}/pdf")
    assert pdf_res.status_code == 200 and pdf_res.data[:4] == b"%PDF"

    # 12. Mock Interview Agent
    iv_start = client.post("/api/interview/start", json={
        "student_id": sid, "job_role": "Python Developer", "category": "Technical", "difficulty": "Medium"
    })
    assert iv_start.status_code == 201
    iv_data = iv_start.get_json()
    answers = [{"question_number": q["question_number"], "answer": "I used Python and SQL to build modular REST APIs with parameterized queries."} for q in iv_data["questions"]]
    iv_submit = client.post("/api/interview/submit", json={"interview_id": iv_data["interview_id"], "answers": answers})
    assert iv_submit.status_code == 200 and iv_submit.get_json()["report"]["scores"]["overall_score"] > 0

    # 13. Reports & Analytics + PDF
    rep_res = client.get("/api/reports/analytics")
    assert rep_res.status_code == 200 and rep_res.get_json()["data"]["overview"]["total_students"] >= 5
    rep_pdf = client.get("/api/reports/pdf")
    assert rep_pdf.status_code == 200 and rep_pdf.data[:4] == b"%PDF"

    # 5. Student deletion
    del_res = client.delete(f"/api/students/{sid}")
    assert del_res.status_code == 200

    print("ALL 17 VERIFICATION CHECKS PASSED SUCCESSFULLY!")


if __name__ == "__main__":
    run_all_tests()
