# CareerCompass — AI-Powered Placement Preparation & Career Guidance Platform

**CareerCompass** is a full-stack Generative AI web application built with **Python (Flask)**, **SQLite**, **Bootstrap 5**, **Chart.js**, **ReportLab**, and the **Google Gemini API**. It is designed for college placement departments, placement officers, and career services to manage and accelerate students' placement readiness—with zero login/registration friction.

---

## Key Features & 5 Specialized AI Agents

1. **Agent 1 — Career Analysis Agent (`agents/career_analysis_agent.py`)**
   - Analyzes student education, technical/soft skills, projects, certifications, and interests.
   - Recommends entry-level and internship roles with compatibility scores, reasoning, and required skills.
2. **Agent 2 — Skill Gap Analysis Agent (`agents/skill_gap_agent.py`)**
   - Compares student skills against target job benchmarks using transparent evaluation criteria (no arbitrary scores).
   - Outputs readiness score, skill gap %, score basis, comparison charts, and missing skills.
3. **Agent 3 — Personalized Learning Roadmap Agent (`agents/learning_roadmap_agent.py`)**
   - Generates 30, 60, or 90-day study plans with weekly tasks, practical projects, and learning resources.
   - Supports task completion tracking and PDF export.
4. **Agent 4 — AI Resume Builder Agent (`agents/resume_builder_agent.py`)**
   - Builds ATS-friendly resumes strictly from verified database records—never invents experience, projects, or certifications.
   - Provides an ATS checklist, keyword suggestions, missing info prompts, and downloadable ReportLab PDFs.
5. **Agent 5 — AI Mock Interview Agent (`agents/mock_interview_agent.py`)**
   - Conducts Technical, HR, and General mock interviews across Easy, Medium, and Hard difficulty levels.
   - Evaluates answers across Technical Knowledge, Communication, Answer Relevance, Problem-Solving, and Confidence (via answer quality), saving full reports to SQLite.

---

## Gemini API Setup Instructions

1. Obtain an API key from [Google AI Studio](https://aistudio.google.com/apikey).
2. Copy `.env.example` to `.env`:
   ```powershell
   copy .env.example .env
   ```
3. Paste your key into `.env`:
   ```env
   GEMINI_API_KEY=your_actual_gemini_api_key_here
   GEMINI_MODEL=gemini-2.5-flash
   ```
4. **Demo Mode:** If `GEMINI_API_KEY` is left blank, CareerCompass automatically runs in clearly labelled **DEMO MODE** so all 5 AI agents and workflows can be demonstrated without an API key.

---

## Installation & Running on Windows (VS Code)

Open PowerShell in `D:\camus ai\CareerCompass`:

```powershell
# 1. Create and activate a virtual environment
python -m venv venv
.\venv\Scripts\Activate.ps1

# 2. Install dependencies
pip install -r requirements.txt

# 3. Run the application
python app.py
```

Open your browser to: **http://127.0.0.1:5000**
Vercel Link: https://career-compass-ten-peach.vercel.app/

---

## Project Workflow

1. **Dashboard (`/`)**: Opens directly to live SQLite KPIs, skills distribution, placement readiness, and recent activity.
2. **Students (`/students`)**: Add, search, filter, edit, delete, and inspect student profiles (pre-seeded with 4 clearly labelled Demo Data students including Rahul Sharma).
3. **Career Analysis (`/career`)**: Run Agent 1 and filter recommendations by category and experience level.
4. **Skill Gap (`/skill-gap`)**: Run Agent 2 to inspect readiness %, skill comparison chart, and score basis.
5. **Learning Roadmaps (`/roadmaps`)**: Run Agent 3, check off tasks, and download roadmap PDFs.
6. **Resume Builder (`/resume`)**: Run Agent 4 and download ATS-friendly PDF resumes.
7. **Mock Interviews (`/interviews`)**: Run Agent 5, submit answers, and view 5-criterion evaluation reports.
8. **Reports (`/reports`)**: View department-wide Chart.js analytics and export Analytics PDFs.
