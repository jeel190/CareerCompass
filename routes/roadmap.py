import json
from flask import Blueprint, jsonify, render_template, request, send_file
from agents.learning_roadmap_agent import run_learning_roadmap
from database.db import db_session
from database.queries import get_student_full_profile
from services.pdf_service import generate_roadmap_pdf

roadmap_bp = Blueprint("roadmap", __name__)


@roadmap_bp.route("/roadmaps")
def roadmap_page():
    return render_template("roadmap.html", active_page="roadmap")


@roadmap_bp.route("/api/roadmaps/generate", methods=["POST"])
def generate_roadmap():
    data = request.get_json(silent=True) or {}
    student_id = data.get("student_id")
    target_role = (data.get("target_role") or "").strip()
    duration_days = int(data.get("duration_days", 30))

    if not student_id or not target_role:
        return jsonify({"success": False, "error": "Student and target role are required."}), 400
    if duration_days not in (30, 60, 90):
        return jsonify({"success": False, "error": "Duration must be 30, 60, or 90 days."}), 400

    profile = get_student_full_profile(int(student_id))
    if not profile:
        return jsonify({"success": False, "error": "Student not found."}), 404

    # Pull latest skill gap missing skills for this student if available
    with db_session() as conn:
        sga = conn.execute(
            "SELECT missing_skills FROM Skill_Gap_Analysis WHERE student_id = ? ORDER BY created_at DESC LIMIT 1",
            (student_id,),
        ).fetchone()
    missing_skills = json.loads(sga["missing_skills"]) if sga else []

    result = run_learning_roadmap(profile, target_role, duration_days, missing_skills)
    ai_data = result["data"]
    is_demo = 1 if result["is_demo_mode"] else 0

    with db_session() as conn:
        cur = conn.execute(
            """
            INSERT INTO Learning_Roadmaps (
                student_id, target_role, duration_days, title, summary,
                recommended_projects, learning_resources, is_demo_mode
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                student_id,
                target_role,
                duration_days,
                ai_data.get("title", f"{duration_days}-Day {target_role} Roadmap"),
                ai_data.get("summary", ""),
                json.dumps(ai_data.get("recommended_projects", [])),
                json.dumps(ai_data.get("learning_resources", [])),
                is_demo,
            ),
        )
        roadmap_id = cur.lastrowid

        for t in ai_data.get("tasks", []):
            conn.execute(
                """
                INSERT INTO Learning_Tasks (
                    roadmap_id, week_number, day_range, title, description, task_type, status
                ) VALUES (?, ?, ?, ?, ?, ?, 'pending')
                """,
                (
                    roadmap_id,
                    int(t.get("week_number", 1)),
                    t.get("day_range", ""),
                    t.get("title", "Learning Task"),
                    t.get("description", ""),
                    t.get("task_type", "Learning"),
                ),
            )

    return jsonify({
        "success": True,
        "roadmap_id": roadmap_id,
        "is_demo_mode": result["is_demo_mode"],
        "mode_label": result["mode_label"],
    }), 201


@roadmap_bp.route("/api/roadmaps", methods=["GET"])
def list_roadmaps():
    student_id = request.args.get("student_id", "").strip()
    query = """
        SELECT lr.*, s.name as student_name
        FROM Learning_Roadmaps lr
        JOIN Students s ON lr.student_id = s.id
    """
    params = []
    if student_id:
        query += " WHERE lr.student_id = ?"
        params.append(int(student_id))
    query += " ORDER BY lr.created_at DESC, lr.id DESC"

    with db_session() as conn:
        roadmaps = [dict(r) for r in conn.execute(query, params).fetchall()]
        for rm in roadmaps:
            rm["recommended_projects"] = json.loads(rm["recommended_projects"] or "[]")
            rm["learning_resources"] = json.loads(rm["learning_resources"] or "[]")
            tasks = [
                dict(t)
                for t in conn.execute(
                    "SELECT * FROM Learning_Tasks WHERE roadmap_id = ? ORDER BY week_number ASC, id ASC",
                    (rm["id"],),
                ).fetchall()
            ]
            rm["tasks"] = tasks
            total = len(tasks)
            done = sum(1 for t in tasks if t["status"] == "completed")
            rm["progress_pct"] = round((done / total) * 100, 1) if total else 0.0

    return jsonify({"success": True, "roadmaps": roadmaps})


@roadmap_bp.route("/api/roadmaps/tasks/<int:task_id>/toggle", methods=["POST"])
def toggle_task(task_id):
    with db_session() as conn:
        task = conn.execute("SELECT status FROM Learning_Tasks WHERE id = ?", (task_id,)).fetchone()
        if not task:
            return jsonify({"success": False, "error": "Task not found."}), 404
        new_status = "completed" if task["status"] == "pending" else "pending"
        conn.execute(
            """
            UPDATE Learning_Tasks
            SET status = ?, completed_at = CASE WHEN ? = 'completed' THEN CURRENT_TIMESTAMP ELSE NULL END
            WHERE id = ?
            """,
            (new_status, new_status, task_id),
        )
    return jsonify({"success": True, "status": new_status})


@roadmap_bp.route("/api/roadmaps/<int:roadmap_id>/pdf", methods=["GET"])
def download_roadmap_pdf(roadmap_id):
    with db_session() as conn:
        rm = conn.execute(
            """
            SELECT lr.*, s.name as student_name
            FROM Learning_Roadmaps lr JOIN Students s ON lr.student_id = s.id
            WHERE lr.id = ?
            """,
            (roadmap_id,),
        ).fetchone()
        if not rm:
            return jsonify({"success": False, "error": "Roadmap not found."}), 404
        tasks = [
            dict(t)
            for t in conn.execute(
                "SELECT * FROM Learning_Tasks WHERE roadmap_id = ? ORDER BY week_number ASC, id ASC",
                (roadmap_id,),
            ).fetchall()
        ]
    filepath, filename = generate_roadmap_pdf(rm["student_name"], dict(rm), tasks)
    return send_file(filepath, as_attachment=True, download_name=filename)
