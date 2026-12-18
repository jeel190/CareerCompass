import json
from services.gemini_service import call_gemini_json

ROLE_BENCHMARKS = {
    "Python Developer": ["Python", "Django", "Flask", "REST API", "SQL", "Git", "Testing", "HTML", "CSS"],
    "Data Analyst": ["SQL", "Python", "Pandas", "Excel", "Statistics", "Power BI", "Data Cleaning", "Visualization"],
    "Full Stack Developer": ["HTML", "CSS", "JavaScript", "React", "Node.js", "SQL", "REST API", "Git", "Testing"],
    "AI/ML Intern": ["Python", "Machine Learning", "Scikit-learn", "Pandas", "NumPy", "SQL", "Deep Learning", "Git"],
    "Junior Software Developer": ["Java", "Python", "SQL", "Data Structures", "Git", "REST API", "Testing", "HTML"],
}

SYSTEM_INSTRUCTION = """
You are Agent 2: Skill Gap Analysis Agent for CareerCompass.
Compare the student's existing skills against industry requirements for the target job role.
IMPORTANT: Do NOT assign arbitrary scores. Explain the exact evaluation criteria and mathematical basis of the gap_percentage and readiness_score (e.g., matched required skills / total benchmark skills).
Return ONLY valid JSON with this exact structure:
{
  "target_role": "Role Name",
  "existing_skills": ["matched skill 1", "matched skill 2"],
  "missing_skills": ["missing skill 1", "missing skill 2"],
  "weak_areas": ["weak area 1", "weak area 2"],
  "recommended_skills": ["recommended skill 1", "recommended skill 2"],
  "skill_comparison": [
    {"skill": "Skill Name", "current_level": integer 0-100, "required_level": integer 0-100}
  ],
  "gap_percentage": float 0-100,
  "readiness_score": float 0-100,
  "score_basis": "Clear explanation of how the scores were computed from matched vs required skills",
  "evaluation_criteria": ["Criterion 1", "Criterion 2", "Criterion 3"],
  "detailed_report": "Comprehensive paragraph analyzing strengths, gaps, and next steps"
}
"""


def _demo_skill_gap(profile, target_role):
    """Consistent, criteria-based DEMO MODE skill gap calculation."""
    student_tech = [s["skill_name"] for s in profile.get("technical_skills", [])]
    student_lower = {s.lower(): s for s in student_tech}

    benchmark = ROLE_BENCHMARKS.get(
        target_role,
        ["Python", "SQL", "Git", "REST API", "Testing", "Problem Solving", "Communication"],
    )

    existing = []
    missing = []
    comparison = []
    for req in benchmark:
        req_l = req.lower()
        matched = any(req_l in sk or sk in req_l for sk in student_lower)
        if matched:
            existing.append(req)
            comparison.append({"skill": req, "current_level": 75, "required_level": 80})
        else:
            missing.append(req)
            comparison.append({"skill": req, "current_level": 15, "required_level": 75})

    total = max(len(benchmark), 1)
    readiness = round((len(existing) / total) * 100, 1)
    gap = round(100.0 - readiness, 1)

    weak_areas = [f"{m} (no verified project or skill entry)" for m in missing[:3]]
    if not weak_areas:
        weak_areas = ["Production deployment & automated testing depth"]

    return {
        "target_role": target_role,
        "existing_skills": existing,
        "missing_skills": missing,
        "weak_areas": weak_areas,
        "recommended_skills": missing[:5],
        "skill_comparison": comparison,
        "gap_percentage": gap,
        "readiness_score": readiness,
        "score_basis": (
            f"[DEMO MODE] Readiness score = ({len(existing)} matched benchmark skills / "
            f"{total} required competencies for {target_role}) * 100 = {readiness}%. "
            f"Skill gap = 100% - {readiness}% = {gap}%."
        ),
        "evaluation_criteria": [
            f"Core Competency Coverage: {len(existing)}/{total} benchmark skills present in student profile",
            "Project Evidence: Verified technologies listed in Student_Projects",
            "Entry-Level Threshold: 70%+ readiness recommended before campus interviews",
        ],
        "detailed_report": (
            f"[DEMO MODE] For the target role '{target_role}', {profile['name']} currently demonstrates "
            f"{len(existing)} of {total} core competencies ({', '.join(existing) or 'None'}). "
            f"Key missing skills to prioritize are: {', '.join(missing) or 'None — focus on advanced projects'}."
        ),
    }


def run_skill_gap_analysis(profile, target_role):
    """Run Agent 2 (Skill Gap Analysis) for a student and target role."""
    if not profile or not target_role:
        raise ValueError("Both student profile and target role are required.")

    payload = {
        "student_name": profile["name"],
        "degree": profile["degree"],
        "cgpa": profile["cgpa"],
        "target_role": target_role,
        "technical_skills": [s["skill_name"] for s in profile.get("technical_skills", [])],
        "soft_skills": [s["skill_name"] for s in profile.get("soft_skills", [])],
        "projects": profile.get("projects", []),
        "certifications": profile.get("certifications", []),
    }
    user_prompt = f"Perform a rigorous skill gap analysis:\n{json.dumps(payload, indent=2)}"

    return call_gemini_json(
        SYSTEM_INSTRUCTION,
        user_prompt,
        lambda: _demo_skill_gap(profile, target_role),
    )
