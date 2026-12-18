import json
from flask import Blueprint, jsonify, render_template, request
from agents.mock_interview_agent import evaluate_interview_answers, generate_interview_questions
from database.db import db_session
from database.queries import get_student_full_profile

interview_bp = Blueprint("interview", __name__)


@interview_bp.route("/interviews")
def interview_page():
    return render_template("interview.html", active_page="interview")


@interview_bp.route("/api/interview/start", methods=["POST"])
def start_interview():
    data = request.get_json(silent=True) or {}
    student_id = data.get("student_id")
    job_role = (data.get("job_role") or "").strip()
    category = data.get("category", "Technical")
    difficulty = data.get("difficulty", "Medium")

    if not student_id or not job_role:
        return jsonify({"success": False, "error": "Student and job role are required."}), 400
    if category not in ("Technical", "HR", "General"):
        return jsonify({"success": False, "error": "Invalid interview category."}), 400
    if difficulty not in ("Easy", "Medium", "Hard"):
        return jsonify({"success": False, "error": "Invalid interview difficulty."}), 400

    profile = get_student_full_profile(int(student_id))
    if not profile:
        return jsonify({"success": False, "error": "Student not found."}), 404

    result = generate_interview_questions(profile, job_role, category, difficulty, num_questions=5)
    questions = result["data"].get("questions", [])
    is_demo = 1 if result["is_demo_mode"] else 0

    with db_session() as conn:
        cur = conn.execute(
            """
            INSERT INTO Mock_Interviews (student_id, job_role, category, difficulty, status, is_demo_mode)
            VALUES (?, ?, ?, ?, 'in_progress', ?)
            """,
            (student_id, job_role, category, difficulty, is_demo),
        )
        interview_id = cur.lastrowid

        for q in questions:
            conn.execute(
                """
                INSERT INTO Interview_Questions (interview_id, question_number, question_text, expected_topics)
                VALUES (?, ?, ?, ?)
                """,
                (
                    interview_id,
                    int(q.get("question_number", 1)),
                    q.get("question_text", ""),
                    json.dumps(q.get("expected_topics", [])),
                ),
            )

    return jsonify({
        "success": True,
        "interview_id": interview_id,
        "is_demo_mode": result["is_demo_mode"],
        "mode_label": result["mode_label"],
        "questions": questions,
    }), 201


@interview_bp.route("/api/interview/submit", methods=["POST"])
def submit_interview():
    data = request.get_json(silent=True) or {}
    interview_id = data.get("interview_id")
    answers = data.get("answers", [])

    if not interview_id or not answers:
        return jsonify({"success": False, "error": "Interview ID and answers are required."}), 400

    with db_session() as conn:
        iv = conn.execute("SELECT * FROM Mock_Interviews WHERE id = ?", (interview_id,)).fetchone()
        if not iv:
            return jsonify({"success": False, "error": "Interview session not found."}), 404
        q_rows = conn.execute(
            "SELECT * FROM Interview_Questions WHERE interview_id = ? ORDER BY question_number ASC",
            (interview_id,),
        ).fetchall()

    profile = get_student_full_profile(iv["student_id"])
    ans_map = {int(a["question_number"]): a.get("answer", "") for a in answers}

    qa_pairs = []
    for q in q_rows:
        q_num = q["question_number"]
        qa_pairs.append({
            "question_number": q_num,
            "question_text": q["question_text"],
            "candidate_answer": ans_map.get(q_num, ""),
        })

    eval_res = evaluate_interview_answers(
        profile, iv["job_role"], iv["category"], iv["difficulty"], qa_pairs
    )
    eval_data = eval_res["data"]
    scores = eval_data.get("scores", {})

    with db_session() as conn:
        for ev in eval_data.get("evaluations", []):
            q_num = int(ev.get("question_number", 0))
            conn.execute(
                """
                UPDATE Interview_Questions
                SET candidate_answer = ?, ai_feedback = ?, suggested_answer = ?, score = ?
                WHERE interview_id = ? AND question_number = ?
                """,
                (
                    ans_map.get(q_num, ""),
                    ev.get("ai_feedback", ""),
                    ev.get("suggested_answer", ""),
                    float(ev.get("score", 0)),
                    interview_id,
                    q_num,
                ),
            )

        conn.execute(
            "UPDATE Mock_Interviews SET status = 'completed' WHERE id = ?",
            (interview_id,),
        )
        conn.execute("DELETE FROM Interview_Results WHERE interview_id = ?", (interview_id,))
        conn.execute(
            """
            INSERT INTO Interview_Results (
                interview_id, technical_knowledge_score, communication_score,
                answer_relevance_score, problem_solving_score, confidence_score,
                overall_score, weak_areas, improvement_suggestions, summary
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                interview_id,
                float(scores.get("technical_knowledge_score", 0)),
                float(scores.get("communication_score", 0)),
                float(scores.get("answer_relevance_score", 0)),
                float(scores.get("problem_solving_score", 0)),
                float(scores.get("confidence_score", 0)),
                float(scores.get("overall_score", 0)),
                json.dumps(eval_data.get("weak_areas", [])),
                json.dumps(eval_data.get("improvement_suggestions", [])),
                eval_data.get("summary", ""),
            ),
        )

    return jsonify({
        "success": True,
        "interview_id": interview_id,
        "is_demo_mode": eval_res["is_demo_mode"],
        "mode_label": eval_res["mode_label"],
        "report": eval_data,
    })


@interview_bp.route("/api/interview/history", methods=["GET"])
def interview_history():
    with db_session() as conn:
        rows = [
            dict(r)
            for r in conn.execute(
                """
                SELECT mi.*, s.name as student_name, ir.overall_score, ir.summary
                FROM Mock_Interviews mi
                JOIN Students s ON mi.student_id = s.id
                LEFT JOIN Interview_Results ir ON mi.id = ir.interview_id
                ORDER BY mi.created_at DESC, mi.id DESC
                """
            ).fetchall()
        ]
    return jsonify({"success": True, "interviews": rows})


@interview_bp.route("/api/interview/<int:interview_id>", methods=["GET"])
def get_interview_detail(interview_id):
    with db_session() as conn:
        iv = conn.execute(
            """
            SELECT mi.*, s.name as student_name
            FROM Mock_Interviews mi JOIN Students s ON mi.student_id = s.id
            WHERE mi.id = ?
            """,
            (interview_id,),
        ).fetchone()
        if not iv:
            return jsonify({"success": False, "error": "Interview not found."}), 404
        questions = [
            dict(q)
            for q in conn.execute(
                "SELECT * FROM Interview_Questions WHERE interview_id = ? ORDER BY question_number ASC",
                (interview_id,),
            ).fetchall()
        ]
        result = conn.execute(
            "SELECT * FROM Interview_Results WHERE interview_id = ?",
            (interview_id,),
        ).fetchone()

    res_dict = dict(result) if result else None
    if res_dict:
        res_dict["weak_areas"] = json.loads(res_dict["weak_areas"] or "[]")
        res_dict["improvement_suggestions"] = json.loads(res_dict["improvement_suggestions"] or "[]")

    return jsonify({
        "success": True,
        "interview": dict(iv),
        "questions": questions,
        "result": res_dict,
    })
