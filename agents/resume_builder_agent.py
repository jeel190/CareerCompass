import json
from services.gemini_service import call_gemini_json

SYSTEM_INSTRUCTION = """
You are Agent 4: AI Resume Builder Agent for CareerCompass.
CRITICAL TRUTHFULNESS RULES:
1. NEVER invent student qualifications, degrees, GPAs, or graduation years.
2. NEVER create fake work experience or internships.
3. NEVER invent certifications, awards, or projects not present in the input JSON.
4. ONLY use verified facts from the provided student profile.
5. Clearly separate suggested wording improvements from verified facts, and list missing_info_prompts if key resume sections (like certifications, GitHub/LinkedIn, or project metrics) are absent.

Return ONLY valid JSON with this exact structure:
{
  "professional_summary": "Concise 2-3 sentence ATS-friendly summary based strictly on verified profile data",
  "improved_projects": [
    {
      "verified_title": "Exact project title from profile",
      "verified_technologies": "Exact technologies from profile",
      "suggested_description": "Polished action-verb bullet points without inventing metrics or fake features"
    }
  ],
  "improved_skills": {
    "technical": ["Verified technical skills grouped/ordered for target role"],
    "soft": ["Verified soft skills"]
  },
  "suggested_keywords": ["ATS keyword 1", "ATS keyword 2"],
  "ats_checklist": [
    {"item": "Checklist item", "status": "Pass" or "Needs Attention", "note": "Why"}
  ],
  "missing_info_prompts": ["Question asking student for missing verified info, if any"]
}
"""


def _demo_resume_builder(profile, target_role):
    """Truthful DEMO MODE resume generator using ONLY verified DB records."""
    tech_skills = [s["skill_name"] for s in profile.get("technical_skills", [])]
    soft_skills = [s["skill_name"] for s in profile.get("soft_skills", [])]
    projects = profile.get("projects", [])
    certs = profile.get("certifications", [])

    summary = (
        f"[DEMO MODE] Motivated {profile['degree']} student ({profile['department']}, "
        f"Class of {profile['graduation_year']}, CGPA {profile['cgpa']}) seeking an entry-level "
        f"{target_role} opportunity. Skilled in {', '.join(tech_skills[:5]) or 'core engineering fundamentals'}."
    )

    improved_projects = []
    for p in projects:
        improved_projects.append({
            "verified_title": p["title"],
            "verified_technologies": p.get("technologies_used", ""),
            "suggested_description": (
                f"Designed and developed {p['title']} using {p.get('technologies_used') or 'core programming tools'}. "
                f"{p.get('description', '').strip()}"
            ).strip(),
        })

    missing_prompts = []
    if not projects:
        missing_prompts.append("No projects recorded in database. Add at least 1-2 academic or personal projects.")
    if not certs:
        missing_prompts.append("No certifications recorded. Add any verified course certificates if completed.")
    missing_prompts.append("Consider adding verified GitHub repository links or measurable project outcomes (if available).")

    checklist = [
        {"item": "Contact Details & Education Present", "status": "Pass", "note": f"{profile['email']} and {profile['degree']} verified."},
        {"item": "Verified Projects Included", "status": "Pass" if projects else "Needs Attention", "note": f"{len(projects)} project(s) from database."},
        {"item": "Certifications Included", "status": "Pass" if certs else "Needs Attention", "note": f"{len(certs)} certification(s) from database."},
        {"item": "No Fabricated Experience", "status": "Pass", "note": "Strictly uses verified database records only."},
    ]

    return {
        "professional_summary": summary,
        "improved_projects": improved_projects,
        "improved_skills": {
            "technical": tech_skills,
            "soft": soft_skills,
        },
        "suggested_keywords": [target_role, "Problem Solving", "Software Engineering"] + tech_skills[:4],
        "ats_checklist": checklist,
        "missing_info_prompts": missing_prompts,
    }


def run_resume_builder(profile, target_role):
    """Run Agent 4 (AI Resume Builder) strictly from verified DB profile."""
    if not profile:
        raise ValueError("Student profile is required.")

    role = target_role or profile.get("preferred_job_role") or "Software Developer"
    verified_payload = {
        "name": profile["name"],
        "email": profile["email"],
        "phone": profile["phone"],
        "education": profile.get("education", []),
        "technical_skills": [s["skill_name"] for s in profile.get("technical_skills", [])],
        "soft_skills": [s["skill_name"] for s in profile.get("soft_skills", [])],
        "projects": profile.get("projects", []),
        "certifications": profile.get("certifications", []),
        "target_role": role,
    }
    user_prompt = (
        "Generate an ATS-friendly resume using ONLY the verified facts below. "
        "Do NOT invent any experience, project, or certification.\n"
        f"{json.dumps(verified_payload, indent=2)}"
    )

    return call_gemini_json(
        SYSTEM_INSTRUCTION,
        user_prompt,
        lambda: _demo_resume_builder(profile, role),
    )
