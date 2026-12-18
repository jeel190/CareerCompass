import json
import os
from flask import Blueprint, jsonify, render_template, request, send_file
from agents.resume_builder_agent import run_resume_builder
from database.db import db_session
from database.queries import get_student_full_profile
from services.pdf_service import generate_resume_pdf

resume_bp = Blueprint("resume", __name__)


@resume_bp.route("/resume")
def resume_page():
    return render_template("resume.html", active_page="resume")


@resume_bp.route("/api/resume/generate", methods=["POST"])
def generate_resume():
    data = request.get_json(silent=True) or {}
    student_id = data.get("student_id")
    target_role = (data.get("target_role") or "").strip()

    if not student_id:
        return jsonify({"success": False, "error": "Please select a student."}), 400

    profile = get_student_full_profile(int(student_id))
    if not profile:
        return jsonify({"success": False, "error": "Student not found."}), 404

    role = target_role or profile.get("preferred_job_role") or "Software Developer"
    result = run_resume_builder(profile, role)
    ai_data = result["data"]
    is_demo = 1 if result["is_demo_mode"] else 0

    pdf_path, _ = generate_resume_pdf(profile, ai_data)

    with db_session() as conn:
        cur = conn.execute(
            """
            INSERT INTO Resumes (
                student_id, target_role, professional_summary, improved_projects,
                improved_skills, suggested_keywords, ats_checklist,
                missing_info_prompts, pdf_path, is_demo_mode
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                student_id,
                role,
                ai_data.get("professional_summary", ""),
                json.dumps(ai_data.get("improved_projects", [])),
                json.dumps(ai_data.get("improved_skills", {})),
                json.dumps(ai_data.get("suggested_keywords", [])),
                json.dumps(ai_data.get("ats_checklist", [])),
                json.dumps(ai_data.get("missing_info_prompts", [])),
                pdf_path,
                is_demo,
            ),
        )
        resume_id = cur.lastrowid

    return jsonify({
        "success": True,
        "resume_id": resume_id,
        "is_demo_mode": result["is_demo_mode"],
        "mode_label": result["mode_label"],
        "resume": ai_data,
        "verified_profile": profile,
    }), 201


@resume_bp.route("/api/resume/history", methods=["GET"])
def resume_history():
    student_id = request.args.get("student_id", "").strip()
    query = """
        SELECT r.*, s.name as student_name, s.email, s.phone, s.college_name, s.degree, s.department, s.graduation_year, s.cgpa
        FROM Resumes r
        JOIN Students s ON r.student_id = s.id
    """
    params = []
    if student_id:
        query += " WHERE r.student_id = ?"
        params.append(int(student_id))
    query += " ORDER BY r.created_at DESC, r.id DESC"

    with db_session() as conn:
        rows = [dict(r) for r in conn.execute(query, params).fetchall()]
        for r in rows:
            r["improved_projects"] = json.loads(r["improved_projects"] or "[]")
            r["improved_skills"] = json.loads(r["improved_skills"] or "{}")
            r["suggested_keywords"] = json.loads(r["suggested_keywords"] or "[]")
            r["ats_checklist"] = json.loads(r["ats_checklist"] or "[]")
            r["missing_info_prompts"] = json.loads(r["missing_info_prompts"] or "[]")

    return jsonify({"success": True, "resumes": rows})


@resume_bp.route("/api/resume/<int:resume_id>/pdf", methods=["GET"])
def download_resume_pdf(resume_id):
    with db_session() as conn:
        row = conn.execute("SELECT * FROM Resumes WHERE id = ?", (resume_id,)).fetchone()
        if not row:
            return jsonify({"success": False, "error": "Resume not found."}), 404

    pdf_path = row["pdf_path"]
    if not pdf_path or not os.path.exists(pdf_path):
        profile = get_student_full_profile(row["student_id"])
        resume_data = {
            "professional_summary": row["professional_summary"],
            "improved_projects": json.loads(row["improved_projects"] or "[]"),
            "improved_skills": json.loads(row["improved_skills"] or "{}"),
        }
        pdf_path, _ = generate_resume_pdf(profile, resume_data)
        with db_session() as conn:
            conn.execute("UPDATE Resumes SET pdf_path = ? WHERE id = ?", (pdf_path, resume_id))

    return send_file(pdf_path, as_attachment=True, download_name=os.path.basename(pdf_path))
