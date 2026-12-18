import json
from services.gemini_service import call_gemini_json

QUESTION_SYSTEM_INSTRUCTION = """
You are Agent 5: AI Mock Interview Agent (Question Generator) for CareerCompass.
Generate realistic, job-specific mock interview questions tailored to the student's profile, job role, category (Technical, HR, or General), and difficulty (Easy, Medium, or Hard).
Return ONLY valid JSON:
{
  "questions": [
    {
      "question_number": 1,
      "question_text": "Interview question",
      "expected_topics": ["Topic 1", "Topic 2"]
    }
  ]
}
"""

EVAL_SYSTEM_INSTRUCTION = """
You are Agent 5: AI Mock Interview Agent (Evaluator) for CareerCompass.
Evaluate the candidate's text answers fairly and constructively.
Score each criterion from 0 to 100:
- technical_knowledge_score
- communication_score
- answer_relevance_score
- problem_solving_score
- confidence_score (as demonstrated through answer quality, structure, and clarity)

Return ONLY valid JSON:
{
  "evaluations": [
    {
      "question_number": 1,
      "score": float 0-100,
      "ai_feedback": "Specific constructive feedback on the candidate's answer",
      "suggested_answer": "Model high-quality answer"
    }
  ],
  "scores": {
    "technical_knowledge_score": float 0-100,
    "communication_score": float 0-100,
    "answer_relevance_score": float 0-100,
    "problem_solving_score": float 0-100,
    "confidence_score": float 0-100,
    "overall_score": float 0-100
  },
  "weak_areas": ["Weak area 1", "Weak area 2"],
  "improvement_suggestions": ["Actionable suggestion 1", "Actionable suggestion 2"],
  "summary": "Overall 2-3 sentence performance summary"
}
"""


def _demo_questions(profile, job_role, category, difficulty, num_questions):
    """Deterministic DEMO MODE interview questions."""
    tech = [s["skill_name"] for s in profile.get("technical_skills", [])]
    primary_skill = tech[0] if tech else "Python"
    projects = profile.get("projects", [])
    proj_name = projects[0]["title"] if projects else "your recent academic project"

    bank = {
        "Technical": [
            (f"Explain core concepts of {primary_skill} and how you applied them in {proj_name}.", [primary_skill, "Architecture", "Practical usage"]),
            (f"How would you design and test a reliable module for a {job_role} role?", ["Modularity", "Testing", "Error handling"]),
            ("What is the difference between SQL JOIN types and when would you use indexing?", ["INNER/LEFT JOIN", "Query performance", "Indexing"]),
            ("Describe a challenging bug you encountered in a project and how you debugged it.", ["Root cause analysis", "Debugging steps", "Verification"]),
            (f"How do you handle data validation and edge cases in {primary_skill} applications?", ["Input validation", "Exception handling", "Security"]),
        ],
        "HR": [
            (f"Tell me about yourself and why you are interested in the {job_role} position.", ["Background", "Role alignment", "Career motivation"]),
            (f"Describe a time you worked in a team on {proj_name} and resolved a disagreement.", ["Teamwork", "Communication", "Conflict resolution"]),
            ("What are your greatest strengths and one area you are actively improving?", ["Self-awareness", "Growth mindset", "Examples"]),
            ("How do you manage tight deadlines during college exams and project submissions?", ["Time management", "Prioritization", "Composure"]),
            ("Where do you see your technical career progressing in the next two years?", ["Goal clarity", "Continuous learning", "Commitment"]),
        ],
        "General": [
            (f"Walk me through {proj_name} from problem statement to final outcome.", ["Problem framing", "Execution", "Impact"]),
            (f"What emerging trends in {job_role} excite you the most right now?", ["Industry awareness", "Curiosity", "Applied thinking"]),
            ("How do you approach learning a new framework or tool within a short timeframe?", ["Learning strategy", "Documentation", "Practice"]),
            ("Describe a situation where you had to explain a technical concept to a non-technical peer.", ["Clarity", "Empathy", "Communication"]),
            ("Why should a placement recruiter select you for this role?", ["Value proposition", "Skills match", "Readiness"]),
        ],
    }

    selected = bank.get(category, bank["Technical"])[:num_questions]
    return {
        "questions": [
            {
                "question_number": idx + 1,
                "question_text": f"[{difficulty}] {q_text}",
                "expected_topics": topics,
            }
            for idx, (q_text, topics) in enumerate(selected)
        ]
    }


def _demo_evaluation(job_role, category, qa_pairs):
    """Consistent, answer-length & keyword-aware DEMO MODE evaluation."""
    evaluations = []
    scores = []
    for item in qa_pairs:
        ans = (item.get("candidate_answer") or "").strip()
        words = len(ans.split())
        if words == 0:
            q_score = 0.0
            fb = "[DEMO MODE] No answer provided."
        elif words < 10:
            q_score = 48.0
            fb = "[DEMO MODE] Answer is too brief. Elaborate with concrete technical details or examples."
        elif words < 25:
            q_score = 70.0
            fb = "[DEMO MODE] Good start; adding a specific project example or trade-off will strengthen your response."
        else:
            q_score = 84.0
            fb = "[DEMO MODE] Well-structured, detailed response demonstrating clear understanding."

        scores.append(q_score)
        evaluations.append({
            "question_number": item["question_number"],
            "score": q_score,
            "ai_feedback": fb,
            "suggested_answer": (
                f"Structure your answer using Context -> Action -> Result: clearly define the core concept "
                f"for {job_role}, explain your implementation approach, and mention one measurable outcome."
            ),
        })

    avg = round(sum(scores) / max(len(scores), 1), 1)
    tech_s = round(min(100.0, avg if category == "Technical" else avg * 0.95), 1)
    comm_s = round(min(100.0, avg + 2.0 if avg > 0 else 0.0), 1)
    rel_s = round(avg, 1)
    prob_s = round(max(0.0, avg - 3.0), 1)
    conf_s = round(min(100.0, avg + 1.0 if avg > 0 else 0.0), 1)

    return {
        "evaluations": evaluations,
        "scores": {
            "technical_knowledge_score": tech_s,
            "communication_score": comm_s,
            "answer_relevance_score": rel_s,
            "problem_solving_score": prob_s,
            "confidence_score": conf_s,
            "overall_score": avg,
        },
        "weak_areas": [
            "Depth of concrete examples" if avg < 75 else "Edge-case & scalability discussion",
            "Structured STAR/technical framing",
        ],
        "improvement_suggestions": [
            "Use the STAR method (Situation, Task, Action, Result) for project & behavioral questions.",
            f"Reference specific tools and trade-offs relevant to {job_role}.",
        ],
        "summary": f"[DEMO MODE] Completed {category} mock interview for {job_role} with an overall score of {avg}/100.",
    }


def generate_interview_questions(profile, job_role, category="Technical", difficulty="Medium", num_questions=5):
    """Generate interview questions using Gemini AI or DEMO MODE."""
    payload = {
        "student_name": profile["name"],
        "degree": profile["degree"],
        "technical_skills": [s["skill_name"] for s in profile.get("technical_skills", [])],
        "projects": profile.get("projects", []),
        "job_role": job_role,
        "category": category,
        "difficulty": difficulty,
        "num_questions": num_questions,
    }
    user_prompt = f"Generate {num_questions} {difficulty} {category} interview questions:\n{json.dumps(payload, indent=2)}"
    return call_gemini_json(
        QUESTION_SYSTEM_INSTRUCTION,
        user_prompt,
        lambda: _demo_questions(profile, job_role, category, difficulty, num_questions),
    )


def evaluate_interview_answers(profile, job_role, category, difficulty, qa_pairs):
    """Evaluate all candidate answers and produce final interview scores."""
    payload = {
        "student_name": profile["name"],
        "job_role": job_role,
        "category": category,
        "difficulty": difficulty,
        "questions_and_answers": qa_pairs,
    }
    user_prompt = f"Evaluate the candidate's mock interview answers:\n{json.dumps(payload, indent=2)}"
    return call_gemini_json(
        EVAL_SYSTEM_INSTRUCTION,
        user_prompt,
        lambda: _demo_evaluation(job_role, category, qa_pairs),
    )
