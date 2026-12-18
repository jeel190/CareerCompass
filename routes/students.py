import re
import sqlite3
from flask import Blueprint, jsonify, render_template, request
from database.db import db_session
from database.queries import get_all_students_summary, get_student_full_profile

students_bp = Blueprint("students", __name__)

EMAIL_REGEX = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


def _validate_student_payload(data):
    required = ["name", "email", "phone", "college_name", "department", "degree", "graduation_year", "cgpa"]
    for field in required:
        if data.get(field) in (None, ""):
            return f"Field '{field.replace('_', ' ').title()}' is required."

    if not EMAIL_REGEX.match(str(data["email"]).strip()):
        return "Please enter a valid email address."

    try:
        grad_year = int(data["graduation_year"])
        if grad_year < 2000 or grad_year > 2035:
            return "Graduation year must be between 2000 and 2035."
    except (ValueError, TypeError):
        return "Graduation year must be a valid integer."

    try:
        cgpa = float(data["cgpa"])
        if cgpa < 0.0 or cgpa > 10.0:
            return "CGPA must be between 0.0 and 10.0."
    except (ValueError, TypeError):
        return "CGPA must be a valid number."

    return None


def _parse_csv_list(val):
    if isinstance(val, list):
        return [str(x).strip() for x in val if str(x).strip()]
    if isinstance(val, str):
        return [x.strip() for x in val.split(",") if x.strip()]
    return []


def _save_related_records(conn, student_id, data):
    conn.execute("DELETE FROM Student_Skills WHERE student_id = ?", (student_id,))
    conn.execute("DELETE FROM Student_Education WHERE student_id = ?", (student_id,))
    conn.execute("DELETE FROM Student_Projects WHERE student_id = ?", (student_id,))
    conn.execute("DELETE FROM Student_Certifications WHERE student_id = ?", (student_id,))

    conn.execute(
        """
        INSERT INTO Student_Education (student_id, institution, degree, department, graduation_year, cgpa)
        VALUES (?, ?, ?, ?, ?, ?)
        """,
        (
            student_id,
            data["college_name"].strip(),
            data["degree"].strip(),
            data["department"].strip(),
            int(data["graduation_year"]),
            float(data["cgpa"]),
        ),
    )

    for skill in _parse_csv_list(data.get("technical_skills", [])):
        conn.execute(
            "INSERT INTO Student_Skills (student_id, skill_name, skill_type) VALUES (?, ?, 'technical')",
            (student_id, skill),
        )
    for skill in _parse_csv_list(data.get("soft_skills", [])):
        conn.execute(
            "INSERT INTO Student_Skills (student_id, skill_name, skill_type) VALUES (?, ?, 'soft')",
            (student_id, skill),
        )

    projects = data.get("projects", [])
    if isinstance(projects, str):
        for title in _parse_csv_list(projects):
            conn.execute(
                "INSERT INTO Student_Projects (student_id, title, description, technologies_used) VALUES (?, ?, '', '')",
                (student_id, title),
            )
    elif isinstance(projects, list):
        for p in projects:
            if isinstance(p, dict) and p.get("title"):
                conn.execute(
                    "INSERT INTO Student_Projects (student_id, title, description, technologies_used) VALUES (?, ?, ?, ?)",
                    (student_id, p["title"].strip(), p.get("description", "").strip(), p.get("technologies_used", "").strip()),
                )
            elif isinstance(p, str) and p.strip():
                conn.execute(
                    "INSERT INTO Student_Projects (student_id, title) VALUES (?, ?)",
                    (student_id, p.strip()),
                )

    certs = data.get("certifications", [])
    if isinstance(certs, str):
        for name in _parse_csv_list(certs):
            conn.execute(
                "INSERT INTO Student_Certifications (student_id, name) VALUES (?, ?)",
                (student_id, name),
            )
    elif isinstance(certs, list):
        for c in certs:
            if isinstance(c, dict) and c.get("name"):
                conn.execute(
                    "INSERT INTO Student_Certifications (student_id, name, issuer, issue_year) VALUES (?, ?, ?, ?)",
                    (student_id, c["name"].strip(), c.get("issuer", "").strip(), str(c.get("issue_year", "")).strip()),
                )
            elif isinstance(c, str) and c.strip():
                conn.execute(
                    "INSERT INTO Student_Certifications (student_id, name) VALUES (?, ?)",
                    (student_id, c.strip()),
                )


@students_bp.route("/students")
def students_page():
    return render_template("students.html", active_page="students")


@students_bp.route("/api/students", methods=["GET"])
def list_students():
    search = request.args.get("search", "").strip()
    department = request.args.get("department", "").strip()
    skill = request.args.get("skill", "").strip()
    students = get_all_students_summary(search=search, department=department, skill=skill)
    return jsonify({"success": True, "students": students})


@students_bp.route("/api/students/<int:student_id>", methods=["GET"])
def get_student(student_id):
    profile = get_student_full_profile(student_id)
    if not profile:
        return jsonify({"success": False, "error": "Student not found."}), 404
    return jsonify({"success": True, "student": profile})


@students_bp.route("/api/students", methods=["POST"])
def create_student():
    data = request.get_json(silent=True) or {}
    err = _validate_student_payload(data)
    if err:
        return jsonify({"success": False, "error": err}), 400

    try:
        with db_session() as conn:
            cur = conn.execute(
                """
                INSERT INTO Students (
                    name, email, phone, college_name, department, degree,
                    graduation_year, cgpa, career_interests, preferred_job_role, is_demo
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 0)
                """,
                (
                    data["name"].strip(),
                    data["email"].strip(),
                    str(data["phone"]).strip(),
                    data["college_name"].strip(),
                    data["department"].strip(),
                    data["degree"].strip(),
                    int(data["graduation_year"]),
                    float(data["cgpa"]),
                    data.get("career_interests", "").strip(),
                    data.get("preferred_job_role", "").strip(),
                ),
            )
            sid = cur.lastrowid
            _save_related_records(conn, sid, data)
    except sqlite3.IntegrityError:
        return jsonify({"success": False, "error": "A student with this email already exists."}), 409

    return jsonify({"success": True, "id": sid, "message": "Student added successfully."}), 201


@students_bp.route("/api/students/<int:student_id>", methods=["PUT"])
def update_student(student_id):
    data = request.get_json(silent=True) or {}
    err = _validate_student_payload(data)
    if err:
        return jsonify({"success": False, "error": err}), 400

    try:
        with db_session() as conn:
            existing = conn.execute("SELECT id FROM Students WHERE id = ?", (student_id,)).fetchone()
            if not existing:
                return jsonify({"success": False, "error": "Student not found."}), 404

            conn.execute(
                """
                UPDATE Students SET
                    name = ?, email = ?, phone = ?, college_name = ?, department = ?,
                    degree = ?, graduation_year = ?, cgpa = ?, career_interests = ?,
                    preferred_job_role = ?, updated_at = CURRENT_TIMESTAMP
                WHERE id = ?
                """,
                (
                    data["name"].strip(),
                    data["email"].strip(),
                    str(data["phone"]).strip(),
                    data["college_name"].strip(),
                    data["department"].strip(),
                    data["degree"].strip(),
                    int(data["graduation_year"]),
                    float(data["cgpa"]),
                    data.get("career_interests", "").strip(),
                    data.get("preferred_job_role", "").strip(),
                    student_id,
                ),
            )
            _save_related_records(conn, student_id, data)
    except sqlite3.IntegrityError:
        return jsonify({"success": False, "error": "Another student already uses this email."}), 409

    return jsonify({"success": True, "message": "Student updated successfully."})


@students_bp.route("/api/students/<int:student_id>", methods=["DELETE"])
def delete_student(student_id):
    with db_session() as conn:
        cur = conn.execute("DELETE FROM Students WHERE id = ?", (student_id,))
        if cur.rowcount == 0:
            return jsonify({"success": False, "error": "Student not found."}), 404
    return jsonify({"success": True, "message": "Student deleted successfully."})
