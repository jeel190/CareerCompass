import json
from database.db import db_session


def get_student_full_profile(student_id):
    """Fetch a student's complete profile including skills, education, projects, and certifications."""
    with db_session() as conn:
        student = conn.execute(
            "SELECT * FROM Students WHERE id = ?", (student_id,)
        ).fetchone()
        if not student:
            return None

        skills = conn.execute(
            "SELECT id, skill_name, skill_type, proficiency_level FROM Student_Skills WHERE student_id = ? ORDER BY id",
            (student_id,),
        ).fetchall()
        education = conn.execute(
            "SELECT id, institution, degree, department, graduation_year, cgpa FROM Student_Education WHERE student_id = ? ORDER BY id",
            (student_id,),
        ).fetchall()
        projects = conn.execute(
            "SELECT id, title, description, technologies_used FROM Student_Projects WHERE student_id = ? ORDER BY id",
            (student_id,),
        ).fetchall()
        certifications = conn.execute(
            "SELECT id, name, issuer, issue_year FROM Student_Certifications WHERE student_id = ? ORDER BY id",
            (student_id,),
        ).fetchall()

    profile = dict(student)
    profile["technical_skills"] = [
        dict(r) for r in skills if r["skill_type"] == "technical"
    ]
    profile["soft_skills"] = [
        dict(r) for r in skills if r["skill_type"] == "soft"
    ]
    profile["education"] = [dict(r) for r in education]
    profile["projects"] = [dict(r) for r in projects]
    profile["certifications"] = [dict(r) for r in certifications]
    return profile


def get_all_students_summary(search="", department="", skill=""):
    """Fetch all students with aggregated technical/soft skills and optional filters."""
    with db_session() as conn:
        query = """
            SELECT DISTINCT s.*
            FROM Students s
            LEFT JOIN Student_Skills sk ON s.id = sk.student_id
            WHERE 1=1
        """
        params = []
        if search:
            query += " AND (LOWER(s.name) LIKE ? OR LOWER(s.preferred_job_role) LIKE ?)"
            like = f"%{search.lower()}%"
            params.extend([like, like])
        if department:
            query += " AND LOWER(s.department) = ?"
            params.append(department.lower())
        if skill:
            query += " AND LOWER(sk.skill_name) LIKE ?"
            params.append(f"%{skill.lower()}%")

        query += " ORDER BY s.created_at DESC, s.id DESC"
        students = [dict(r) for r in conn.execute(query, params).fetchall()]

        for st in students:
            sk_rows = conn.execute(
                "SELECT skill_name, skill_type FROM Student_Skills WHERE student_id = ?",
                (st["id"],),
            ).fetchall()
            st["technical_skills"] = [
                r["skill_name"] for r in sk_rows if r["skill_type"] == "technical"
            ]
            st["soft_skills"] = [
                r["skill_name"] for r in sk_rows if r["skill_type"] == "soft"
            ]
            st["project_count"] = conn.execute(
                "SELECT COUNT(*) FROM Student_Projects WHERE student_id = ?",
                (st["id"],),
            ).fetchone()[0]
    return students


def get_dashboard_metrics():
    """Compute real-time dashboard statistics and chart datasets from SQLite."""
    with db_session() as conn:
        total_students = conn.execute("SELECT COUNT(*) FROM Students").fetchone()[0]
        career_analyses = conn.execute(
            "SELECT COUNT(DISTINCT student_id) FROM Career_Recommendations"
        ).fetchone()[0]
        resumes_generated = conn.execute("SELECT COUNT(*) FROM Resumes").fetchone()[0]
        mock_interviews = conn.execute(
            "SELECT COUNT(*) FROM Mock_Interviews WHERE status = 'completed'"
        ).fetchone()[0]

        # Students considered placement-ready: readiness_score >= 60 OR interview overall_score >= 70 OR compatibility_score >= 85
        ready_rows = conn.execute(
            """
            SELECT DISTINCT s.id
            FROM Students s
            LEFT JOIN Skill_Gap_Analysis sga ON s.id = sga.student_id
            LEFT JOIN Mock_Interviews mi ON s.id = mi.student_id
            LEFT JOIN Interview_Results ir ON mi.id = ir.interview_id
            WHERE COALESCE(sga.readiness_score, 0) >= 60
               OR COALESCE(ir.overall_score, 0) >= 70
            """
        ).fetchall()
        ready_count = len(ready_rows)

        # Skills distribution (top 8 technical skills)
        skill_dist = [
            dict(r)
            for r in conn.execute(
                """
                SELECT skill_name, COUNT(*) as count
                FROM Student_Skills
                WHERE skill_type = 'technical'
                GROUP BY LOWER(skill_name)
                ORDER BY count DESC, skill_name ASC
                LIMIT 8
                """
            ).fetchall()
        ]

        # Placement readiness buckets
        all_students = conn.execute("SELECT id, name, department, cgpa, preferred_job_role, is_demo, created_at FROM Students ORDER BY id DESC").fetchall()
        readiness_buckets = {"Ready (70%+)": 0, "Developing (45-69%)": 0, "Needs Focus (<45%)": 0, "Not Assessed": 0}
        for st in all_students:
            sga = conn.execute(
                "SELECT readiness_score FROM Skill_Gap_Analysis WHERE student_id = ? ORDER BY created_at DESC LIMIT 1",
                (st["id"],),
            ).fetchone()
            ir = conn.execute(
                """
                SELECT ir.overall_score FROM Interview_Results ir
                JOIN Mock_Interviews mi ON ir.interview_id = mi.id
                WHERE mi.student_id = ? ORDER BY ir.created_at DESC LIMIT 1
                """,
                (st["id"],),
            ).fetchone()
            scores = []
            if sga:
                scores.append(sga["readiness_score"])
            if ir:
                scores.append(ir["overall_score"])
            if not scores:
                readiness_buckets["Not Assessed"] += 1
            else:
                avg = sum(scores) / len(scores)
                if avg >= 70:
                    readiness_buckets["Ready (70%+)"] += 1
                elif avg >= 45:
                    readiness_buckets["Developing (45-69%)"] += 1
                else:
                    readiness_buckets["Needs Focus (<45%)"] += 1

        # Recent student activity across modules
        activities = []
        for r in conn.execute(
            """
            SELECT s.name as student_name, 'Career Analysis' as activity_type,
                   cr.job_role as detail, cr.created_at, cr.is_demo_mode
            FROM Career_Recommendations cr JOIN Students s ON cr.student_id = s.id
            ORDER BY cr.created_at DESC LIMIT 3
            """
        ).fetchall():
            activities.append(dict(r))
        for r in conn.execute(
            """
            SELECT s.name as student_name, 'Skill Gap Analysis' as activity_type,
                   sga.target_role || ' (' || ROUND(sga.readiness_score, 1) || '% ready)' as detail,
                   sga.created_at, sga.is_demo_mode
            FROM Skill_Gap_Analysis sga JOIN Students s ON sga.student_id = s.id
            ORDER BY sga.created_at DESC LIMIT 3
            """
        ).fetchall():
            activities.append(dict(r))
        for r in conn.execute(
            """
            SELECT s.name as student_name, 'Mock Interview' as activity_type,
                   mi.job_role || ' - ' || mi.category as detail, mi.created_at, mi.is_demo_mode
            FROM Mock_Interviews mi JOIN Students s ON mi.student_id = s.id
            ORDER BY mi.created_at DESC LIMIT 3
            """
        ).fetchall():
            activities.append(dict(r))
        for r in conn.execute(
            """
            SELECT s.name as student_name, 'Resume Built' as activity_type,
                   res.target_role as detail, res.created_at, res.is_demo_mode
            FROM Resumes res JOIN Students s ON res.student_id = s.id
            ORDER BY res.created_at DESC LIMIT 3
            """
        ).fetchall():
            activities.append(dict(r))

        activities.sort(key=lambda x: x["created_at"] or "", reverse=True)

        recent_students = [dict(r) for r in all_students[:5]]

        # Roadmap task completion stats
        total_tasks = conn.execute("SELECT COUNT(*) FROM Learning_Tasks").fetchone()[0]
        completed_tasks = conn.execute(
            "SELECT COUNT(*) FROM Learning_Tasks WHERE status = 'completed'"
        ).fetchone()[0]

    return {
        "stats": {
            "total_students": total_students,
            "career_analyses": career_analyses,
            "resumes_generated": resumes_generated,
            "mock_interviews": mock_interviews,
            "students_ready": ready_count,
            "total_tasks": total_tasks,
            "completed_tasks": completed_tasks,
        },
        "skills_distribution": skill_dist,
        "placement_readiness": readiness_buckets,
        "recent_activities": activities[:8],
        "recent_students": recent_students,
    }
