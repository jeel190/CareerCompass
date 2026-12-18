import json
from services.gemini_service import call_gemini_json

SYSTEM_INSTRUCTION = """
You are Agent 3: Personalized Learning Roadmap Agent for CareerCompass.
Generate a structured 30, 60, or 90-day learning roadmap tailored to the student's target role and skill gaps.
Include weekly learning schedules, daily/weekly tasks, practical projects, and learning resources.
Return ONLY valid JSON with this exact structure:
{
  "title": "Roadmap Title",
  "summary": "2-sentence overview of the learning strategy",
  "recommended_projects": ["Project 1 with tech stack", "Project 2 with tech stack"],
  "learning_resources": ["Resource 1", "Resource 2", "Resource 3"],
  "tasks": [
    {
      "week_number": 1,
      "day_range": "Days 1-7",
      "title": "Task Title",
      "description": "Specific daily/weekly learning and practice actions",
      "task_type": "Learning" or "Practice" or "Project"
    }
  ]
}
"""


def _demo_roadmap(profile, target_role, duration_days, missing_skills):
    """Deterministic DEMO MODE roadmap covering 30, 60, or 90 days."""
    weeks = max(4, duration_days // 7)
    focus_skills = missing_skills or ["Core Frameworks", "REST APIs", "Git & Version Control", "Automated Testing", "System Design Basics"]

    tasks = []
    for w in range(1, weeks + 1):
        start_day = (w - 1) * 7 + 1
        end_day = min(w * 7, duration_days)
        skill = focus_skills[(w - 1) % len(focus_skills)]
        if w == weeks:
            tasks.append({
                "week_number": w,
                "day_range": f"Days {start_day}-{end_day}",
                "title": f"Capstone {target_role} Project & Mock Review",
                "description": f"[DEMO MODE] Build and document an end-to-end {target_role} project integrating {', '.join(focus_skills[:3])}.",
                "task_type": "Project",
            })
        elif w % 2 == 1:
            tasks.append({
                "week_number": w,
                "day_range": f"Days {start_day}-{end_day}",
                "title": f"Master {skill} Fundamentals",
                "description": f"[DEMO MODE] Daily 1.5h structured study + 5 hands-on exercises on {skill}.",
                "task_type": "Learning",
            })
        else:
            tasks.append({
                "week_number": w,
                "day_range": f"Days {start_day}-{end_day}",
                "title": f"Applied {skill} Mini-Module",
                "description": f"[DEMO MODE] Implement a practical mini-module using {skill} and push clean commits to GitHub.",
                "task_type": "Practice",
            })

    return {
        "title": f"{duration_days}-Day {target_role} Placement Roadmap for {profile['name']}",
        "summary": f"[DEMO MODE] Structured {duration_days}-day ({weeks}-week) plan addressing {len(focus_skills)} priority skill gaps for {target_role}.",
        "recommended_projects": [
            f"{target_role} Portfolio API & Dashboard",
            f"Automated Test Suite & CI Workflow for {profile['name']}'s Existing Project",
        ],
        "learning_resources": [
            f"Official Documentation & Tutorials for {focus_skills[0]}",
            "Git & GitHub Interactive Branching Guide",
            "GeeksforGeeks / LeetCode Entry-Level Interview Track",
        ],
        "tasks": tasks,
    }


def run_learning_roadmap(profile, target_role, duration_days, missing_skills=None):
    """Run Agent 3 (Personalized Learning Roadmap)."""
    if duration_days not in (30, 60, 90):
        raise ValueError("Duration must be 30, 60, or 90 days.")

    missing = missing_skills or []
    payload = {
        "student_name": profile["name"],
        "degree": profile["degree"],
        "target_role": target_role,
        "duration_days": duration_days,
        "existing_skills": [s["skill_name"] for s in profile.get("technical_skills", [])],
        "missing_skills": missing,
    }
    user_prompt = f"Create a {duration_days}-day personalized learning roadmap:\n{json.dumps(payload, indent=2)}"

    return call_gemini_json(
        SYSTEM_INSTRUCTION,
        user_prompt,
        lambda: _demo_roadmap(profile, target_role, duration_days, missing),
    )
