import json
from collections import Counter
from flask import Blueprint, jsonify, render_template, send_file
from database.db import db_session
from services.pdf_service import generate_analytics_pdf

reports_bp = Blueprint("reports", __name__)


def _build_analytics_data():
    with db_session() as conn:
        total_students = conn.execute("SELECT COUNT(*) FROM Students").fetchone()[0]
        students_analyzed = conn.execute(
            "SELECT COUNT(DISTINCT student_id) FROM Career_Recommendations"
        ).fetchone()[0]
        resumes_generated = conn.execute("SELECT COUNT(*) FROM Resumes").fetchone()[0]
        completed_interviews = conn.execute(
            "SELECT COUNT(*) FROM Mock_Interviews WHERE status = 'completed'"
        ).fetchone()[0]
        avg_iv = conn.execute(
            "SELECT COALESCE(AVG(overall_score), 0) FROM Interview_Results"
        ).fetchone()[0]

        total_tasks = conn.execute("SELECT COUNT(*) FROM Learning_Tasks").fetchone()[0]
        done_tasks = conn.execute(
            "SELECT COUNT(*) FROM Learning_Tasks WHERE status = 'completed'"
        ).fetchone()[0]
        roadmap_pct = round((done_tasks / total_tasks) * 100, 1) if total_tasks else 0.0

        top_roles = [
            dict(r)
            for r in conn.execute(
                """
                SELECT job_role, COUNT(*) as count
                FROM Career_Recommendations
                GROUP BY job_role
                ORDER BY count DESC
                LIMIT 6
                """
            ).fetchall()
        ]

        # Common skill gaps across all Skill_Gap_Analysis records
        gap_counter = Counter()
        for row in conn.execute("SELECT missing_skills FROM Skill_Gap_Analysis").fetchall():
            for sk in json.loads(row["missing_skills"] or "[]"):
                gap_counter[sk] += 1
        common_gaps = [{"skill": k, "count": v} for k, v in gap_counter.most_common(8)]

        # Interview average breakdown across 5 criteria
        iv_breakdown = conn.execute(
            """
            SELECT
                COALESCE(ROUND(AVG(technical_knowledge_score), 1), 0) as technical,
                COALESCE(ROUND(AVG(communication_score), 1), 0) as communication,
                COALESCE(ROUND(AVG(answer_relevance_score), 1), 0) as relevance,
                COALESCE(ROUND(AVG(problem_solving_score), 1), 0) as problem_solving,
                COALESCE(ROUND(AVG(confidence_score), 1), 0) as confidence
            FROM Interview_Results
            """
        ).fetchone()

        # Student-wise placement readiness table
        students = conn.execute("SELECT id, name, department, cgpa, preferred_job_role FROM Students ORDER BY name").fetchall()
        readiness_list = []
        for s in students:
            sga = conn.execute(
                "SELECT readiness_score FROM Skill_Gap_Analysis WHERE student_id = ? ORDER BY created_at DESC LIMIT 1",
                (s["id"],),
            ).fetchone()
            ir = conn.execute(
                """
                SELECT ir.overall_score FROM Interview_Results ir
                JOIN Mock_Interviews mi ON ir.interview_id = mi.id
                WHERE mi.student_id = ? ORDER BY ir.created_at DESC LIMIT 1
                """,
                (s["id"],),
            ).fetchone()
            res_cnt = conn.execute("SELECT COUNT(*) FROM Resumes WHERE student_id = ?", (s["id"],)).fetchone()[0]

            skill_ready = round(sga["readiness_score"], 1) if sga else None
            iv_score = round(ir["overall_score"], 1) if ir else None
            vals = [v for v in (skill_ready, iv_score) if v is not None]
            overall = round(sum(vals) / len(vals), 1) if vals else 0.0
            status = "Ready" if overall >= 70 else ("Developing" if overall >= 45 else "Needs Preparation")

            readiness_list.append({
                "id": s["id"],
                "name": s["name"],
                "department": s["department"],
                "cgpa": s["cgpa"],
                "preferred_job_role": s["preferred_job_role"],
                "skill_readiness": skill_ready,
                "interview_score": iv_score,
                "resumes_count": res_cnt,
                "overall_readiness": overall,
                "status": status,
            })

    return {
        "overview": {
            "total_students": total_students,
            "students_analyzed": students_analyzed,
            "resumes_generated": resumes_generated,
            "completed_interviews": completed_interviews,
            "avg_interview_score": round(avg_iv, 1),
            "roadmap_completion_pct": roadmap_pct,
            "total_tasks": total_tasks,
            "completed_tasks": done_tasks,
        },
        "top_roles": top_roles,
        "common_gaps": common_gaps,
        "interview_breakdown": dict(iv_breakdown) if iv_breakdown else {},
        "student_readiness": readiness_list,
    }


@reports_bp.route("/reports")
def reports_page():
    return render_template("reports.html", active_page="reports")


@reports_bp.route("/api/reports/analytics", methods=["GET"])
def analytics_api():
    return jsonify({"success": True, "data": _build_analytics_data()})


@reports_bp.route("/api/reports/pdf", methods=["GET"])
def analytics_pdf():
    data = _build_analytics_data()
    filepath, filename = generate_analytics_pdf(data)
    return send_file(filepath, as_attachment=True, download_name=filename)
