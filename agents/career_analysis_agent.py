import json
from services.gemini_service import call_gemini_json

SYSTEM_INSTRUCTION = """
You are Agent 1: Career Analysis Agent for CareerCompass, an engineering college placement platform.
Analyze the student's education, technical skills, soft skills, projects, certifications, and career interests.
Recommend 4 realistic, entry-level or internship job roles suited for a college student.
Return ONLY valid JSON with this exact structure:
{
  "student_summary": "Brief 2-sentence analysis of the student's profile",
  "recommendations": [
    {
      "job_role": "Role Title",
      "category": "Technical" or "Non-Technical",
      "experience_level": "Entry-Level" or "Internship",
      "compatibility_score": integer 0-100,
      "reason": "Specific explanation referencing the student's actual skills/projects",
      "required_technical_skills": ["skill1", "skill2"],
      "required_soft_skills": ["skill1", "skill2"],
      "description": "1-2 sentence role description",
      "career_suggestions": ["Actionable entry-level step 1", "Actionable step 2"]
    }
  ]
}
"""


def _demo_career_analysis(profile):
    """Deterministic DEMO MODE career analysis based on actual student profile."""
    tech = [s["skill_name"] for s in profile.get("technical_skills", [])]
    tech_lower = {s.lower() for s in tech}
    preferred = profile.get("preferred_job_role") or "Software Developer"
    projects = [p["title"] for p in profile.get("projects", [])]

    recs = []
    if "python" in tech_lower:
        recs.append({
            "job_role": "Python Developer",
            "category": "Technical",
            "experience_level": "Entry-Level",
            "compatibility_score": 88 if "sql" in tech_lower else 80,
            "reason": f"[DEMO MODE] Matches Python skill and project background ({', '.join(projects) or 'academic coursework'}).",
            "required_technical_skills": ["Python", "Django/Flask", "SQL", "REST APIs", "Git"],
            "required_soft_skills": ["Problem Solving", "Communication", "Teamwork"],
            "description": "Builds backend web services, automation scripts, and database-driven applications in Python.",
            "career_suggestions": [
                "Apply for Junior Python Developer and Backend Intern roles",
                "Build a REST API project using Flask or Django",
            ],
        })

    if "sql" in tech_lower or "pandas" in tech_lower or "excel" in tech_lower:
        recs.append({
            "job_role": "Data Analyst",
            "category": "Technical",
            "experience_level": "Entry-Level",
            "compatibility_score": 84 if "pandas" in tech_lower else 76,
            "reason": "[DEMO MODE] Strong alignment with SQL/data handling skills and analytical coursework.",
            "required_technical_skills": ["SQL", "Python", "Pandas", "Excel", "Data Visualization"],
            "required_soft_skills": ["Analytical Thinking", "Presentation", "Attention to Detail"],
            "description": "Analyzes structured datasets, writes SQL queries, and builds reporting dashboards.",
            "career_suggestions": [
                "Create 2 end-to-end exploratory data analysis notebooks",
                "Practice SQL joins, aggregations, and window functions",
            ],
        })

    if "javascript" in tech_lower or "react" in tech_lower or "html" in tech_lower:
        recs.append({
            "job_role": "Junior Software Developer",
            "category": "Technical",
            "experience_level": "Entry-Level",
            "compatibility_score": 82,
            "reason": "[DEMO MODE] Web fundamentals (HTML/CSS/JS) and programming skills support full-stack entry roles.",
            "required_technical_skills": ["HTML", "CSS", "JavaScript", "Python/Java", "SQL", "Git"],
            "required_soft_skills": ["Teamwork", "Adaptability", "Communication"],
            "description": "Contributes to frontend and backend feature development in agile engineering teams.",
            "career_suggestions": [
                "Contribute to a full-stack CRUD web application",
                "Practice data structures and debugging fundamentals",
            ],
        })

    recs.append({
        "job_role": "AI/ML Intern" if "python" in tech_lower else "Associate Technical Consultant",
        "category": "Technical" if "python" in tech_lower else "Non-Technical",
        "experience_level": "Internship",
        "compatibility_score": 78 if "python" in tech_lower else 72,
        "reason": f"[DEMO MODE] Aligns with career interests ({profile.get('career_interests', 'Technology')}) and CGPA ({profile.get('cgpa', 'N/A')}).",
        "required_technical_skills": ["Python", "Machine Learning Basics", "Data Preprocessing", "SQL"] if "python" in tech_lower else ["Documentation", "SQL Basics", "Requirement Analysis"],
        "required_soft_skills": ["Curiosity", "Communication", "Collaboration"],
        "description": "Assists engineering teams with prototyping models, evaluating datasets, or technical delivery.",
        "career_suggestions": [
            f"Target {preferred} internships and campus placement drives",
            "Document project outcomes with measurable metrics",
        ],
    })

    return {
        "student_summary": f"[DEMO MODE] {profile['name']} ({profile['degree']}, CGPA {profile['cgpa']}) shows strong potential for {preferred} and related entry-level roles.",
        "recommendations": recs[:4],
    }


def run_career_analysis(profile):
    """Run Agent 1 (Career Analysis) on a student's full profile."""
    if not profile:
        raise ValueError("Student profile is required for career analysis.")

    prompt_payload = {
        "name": profile["name"],
        "degree": profile["degree"],
        "department": profile["department"],
        "graduation_year": profile["graduation_year"],
        "cgpa": profile["cgpa"],
        "technical_skills": [s["skill_name"] for s in profile.get("technical_skills", [])],
        "soft_skills": [s["skill_name"] for s in profile.get("soft_skills", [])],
        "projects": profile.get("projects", []),
        "certifications": profile.get("certifications", []),
        "career_interests": profile.get("career_interests", ""),
        "preferred_job_role": profile.get("preferred_job_role", ""),
    }
    user_prompt = f"Analyze this student profile and recommend suitable job roles:\n{json.dumps(prompt_payload, indent=2)}"

    return call_gemini_json(
        SYSTEM_INSTRUCTION,
        user_prompt,
        lambda: _demo_career_analysis(profile),
    )
