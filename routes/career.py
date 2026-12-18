import json
from flask import Blueprint, jsonify, render_template, request
from agents.career_analysis_agent import run_career_analysis
from agents.skill_gap_agent import run_skill_gap_analysis
from database.db import db_session
from database.queries import get_student_full_profile

career_bp = Blueprint("career", __name__)


@career_bp.route("/career")
def career_page():
    return render_template("career.html", active_page="career")


@career_bp.route("/skill-gap")
def skill_gap_page():
    return render_template("skill_gap.html", active_page="skill_gap")


@career_bp.route("/api/career/analyze", methods=["POST"])
def analyze_career():
    data = request.get_json(silent=True) or {}
    student_id = data.get("student_id")
    if not student_id:
        return jsonify({"success": False, "error": "Please select a student."}), 400

    profile = get_student_full_profile(int(student_id))
    if not profile:
        return jsonify({"success": False, "error": "Student not found."}), 404

    result = run_career_analysis(profile)
    ai_data = result["data"]
    is_demo = 1 if result["is_demo_mode"] else 0

    with db_session() as conn:
        conn.execute("DELETE FROM Career_Recommendations WHERE student_id = ?", (student_id,))
        for rec in ai_data.get("recommendations", []):
            conn.execute(
                """
                INSERT INTO Career_Recommendations (
                    student_id, job_role, category, experience_level, compatibility_score,
                    reason, required_technical_skills, required_soft_skills, description,
                    career_suggestions, is_demo_mode
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    student_id,
                    rec.get("job_role", "Software Developer"),
                    rec.get("category", "Technical"),
                    rec.get("experience_level", "Entry-Level"),
                    int(rec.get("compatibility_score", 75)),
                    rec.get("reason", ""),
                    json.dumps(rec.get("required_technical_skills", [])),
                    json.dumps(rec.get("required_soft_skills", [])),
                    rec.get("description", ""),
                    json.dumps(rec.get("career_suggestions", [])),
                    is_demo,
                ),
            )

    return jsonify({
        "success": True,
        "is_demo_mode": result["is_demo_mode"],
        "mode_label": result["mode_label"],
        "student_summary": ai_data.get("student_summary", ""),
        "recommendations": ai_data.get("recommendations", []),
    })


@career_bp.route("/api/career/recommendations", methods=["GET"])
def list_recommendations():
    student_id = request.args.get("student_id", "").strip()
    category = request.args.get("category", "").strip()
    experience_level = request.args.get("experience_level", "").strip()

    query = """
        SELECT cr.*, s.name as student_name, s.department
        FROM Career_Recommendations cr
        JOIN Students s ON cr.student_id = s.id
        WHERE 1=1
    """
    params = []
    if student_id:
        query += " AND cr.student_id = ?"
        params.append(int(student_id))
    if category:
        query += " AND LOWER(cr.category) = ?"
        params.append(category.lower())
    if experience_level:
        query += " AND LOWER(cr.experience_level) = ?"
        params.append(experience_level.lower())
    query += " ORDER BY cr.compatibility_score DESC, cr.created_at DESC"

    with db_session() as conn:
        rows = [dict(r) for r in conn.execute(query, params).fetchall()]
        for r in rows:
            r["required_technical_skills"] = json.loads(r["required_technical_skills"] or "[]")
            r["required_soft_skills"] = json.loads(r["required_soft_skills"] or "[]")
            r["career_suggestions"] = json.loads(r["career_suggestions"] or "[]")

    return jsonify({"success": True, "recommendations": rows})


@career_bp.route("/api/skill-gap/analyze", methods=["POST"])
def analyze_skill_gap():
    data = request.get_json(silent=True) or {}
    student_id = data.get("student_id")
    target_role = (data.get("target_role") or "").strip()

    if not student_id or not target_role:
        return jsonify({"success": False, "error": "Student and target role are required."}), 400

    profile = get_student_full_profile(int(student_id))
    if not profile:
        return jsonify({"success": False, "error": "Student not found."}), 404

    result = run_skill_gap_analysis(profile, target_role)
    ai_data = result["data"]
    is_demo = 1 if result["is_demo_mode"] else 0

    with db_session() as conn:
        cur = conn.execute(
            """
            INSERT INTO Skill_Gap_Analysis (
                student_id, target_role, existing_skills, missing_skills, weak_areas,
                recommended_skills, skill_comparison, gap_percentage, readiness_score,
                score_basis, evaluation_criteria, detailed_report, is_demo_mode
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                student_id,
                ai_data.get("target_role", target_role),
                json.dumps(ai_data.get("existing_skills", [])),
                json.dumps(ai_data.get("missing_skills", [])),
                json.dumps(ai_data.get("weak_areas", [])),
                json.dumps(ai_data.get("recommended_skills", [])),
                json.dumps(ai_data.get("skill_comparison", [])),
                float(ai_data.get("gap_percentage", 0)),
                float(ai_data.get("readiness_score", 0)),
                ai_data.get("score_basis", ""),
                json.dumps(ai_data.get("evaluation_criteria", [])),
                ai_data.get("detailed_report", ""),
                is_demo,
            ),
        )
        analysis_id = cur.lastrowid

    return jsonify({
        "success": True,
        "id": analysis_id,
        "is_demo_mode": result["is_demo_mode"],
        "mode_label": result["mode_label"],
        "analysis": ai_data,
    })


@career_bp.route("/api/skill-gap/history", methods=["GET"])
def skill_gap_history():
    student_id = request.args.get("student_id", "").strip()
    query = """
        SELECT sga.*, s.name as student_name
        FROM Skill_Gap_Analysis sga
        JOIN Students s ON sga.student_id = s.id
    """
    params = []
    if student_id:
        query += " WHERE sga.student_id = ?"
        params.append(int(student_id))
    query += " ORDER BY sga.created_at DESC, sga.id DESC"

    with db_session() as conn:
        rows = [dict(r) for r in conn.execute(query, params).fetchall()]
        for r in rows:
            for k in ("existing_skills", "missing_skills", "weak_areas", "recommended_skills", "skill_comparison", "evaluation_criteria"):
                r[k] = json.loads(r[k] or "[]")

    return jsonify({"success": True, "history": rows})
