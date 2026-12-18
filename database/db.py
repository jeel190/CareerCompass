import json
import os
import sqlite3
from contextlib import contextmanager
from config import Config


def get_connection():
    """Create a SQLite connection with foreign keys and Row factory enabled."""
    os.makedirs(os.path.dirname(Config.DATABASE_PATH), exist_ok=True)
    conn = sqlite3.connect(Config.DATABASE_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON;")
    return conn


@contextmanager
def db_session():
    """Context manager for safe transactional database access."""
    conn = get_connection()
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def init_db():
    """Initialize all 13 database tables and seed demo records if empty."""
    with open(Config.SCHEMA_PATH, "r", encoding="utf-8") as f:
        schema_sql = f.read()

    with db_session() as conn:
        conn.executescript(schema_sql)
        count = conn.execute("SELECT COUNT(*) FROM Students").fetchone()[0]
        if count == 0:
            seed_demo_data(conn)


def seed_demo_data(conn):
    """Insert clearly labelled sample demo students and initial records."""
    demo_students = [
        {
            "name": "Rahul Sharma",
            "email": "rahul.sharma.demo@college.edu",
            "phone": "9876543210",
            "college_name": "National Institute of Engineering",
            "department": "Computer Science",
            "degree": "B.Tech Computer Science",
            "graduation_year": 2027,
            "cgpa": 8.2,
            "career_interests": "Artificial Intelligence and Software Development",
            "preferred_job_role": "Python Developer",
            "tech_skills": ["Python", "Java", "SQL", "HTML", "CSS"],
            "soft_skills": ["Communication", "Teamwork", "Problem Solving"],
            "projects": [
                {
                    "title": "Student Management System",
                    "description": "Built a CRUD web application for managing student records and attendance.",
                    "technologies_used": "Python, SQL, HTML, CSS",
                }
            ],
            "certifications": [
                {
                    "name": "Python for Everybody",
                    "issuer": "Coursera",
                    "issue_year": "2025",
                }
            ],
        },
        {
            "name": "Priya Patel",
            "email": "priya.patel.demo@college.edu",
            "phone": "9876543211",
            "college_name": "National Institute of Engineering",
            "department": "Information Technology",
            "degree": "B.Tech Information Technology",
            "graduation_year": 2027,
            "cgpa": 8.7,
            "career_interests": "Data Science, Analytics, and Machine Learning",
            "preferred_job_role": "Data Analyst",
            "tech_skills": ["Python", "SQL", "Pandas", "Excel", "Statistics", "Power BI"],
            "soft_skills": ["Analytical Thinking", "Presentation", "Time Management"],
            "projects": [
                {
                    "title": "Campus Placement Trend Analyzer",
                    "description": "Analyzed historical placement datasets to visualize hiring trends across departments.",
                    "technologies_used": "Python, Pandas, Matplotlib, SQL",
                }
            ],
            "certifications": [
                {
                    "name": "Google Data Analytics Certificate",
                    "issuer": "Google",
                    "issue_year": "2025",
                }
            ],
        },
        {
            "name": "Arjun Verma",
            "email": "arjun.verma.demo@college.edu",
            "phone": "9876543212",
            "college_name": "National Institute of Engineering",
            "department": "Computer Science",
            "degree": "B.Tech Computer Science",
            "graduation_year": 2026,
            "cgpa": 7.9,
            "career_interests": "Full-Stack Web Engineering and Cloud Systems",
            "preferred_job_role": "Full Stack Developer",
            "tech_skills": ["JavaScript", "React", "Node.js", "HTML", "CSS", "Git", "MongoDB"],
            "soft_skills": ["Leadership", "Teamwork", "Adaptability"],
            "projects": [
                {
                    "title": "College Event Portal",
                    "description": "Developed an event registration and schedule tracker for technical fests.",
                    "technologies_used": "React, Node.js, MongoDB",
                }
            ],
            "certifications": [
                {
                    "name": "Responsive Web Design",
                    "issuer": "freeCodeCamp",
                    "issue_year": "2025",
                }
            ],
        },
        {
            "name": "Sneha Nair",
            "email": "sneha.nair.demo@college.edu",
            "phone": "9876543213",
            "college_name": "National Institute of Engineering",
            "department": "Electronics & Communication",
            "degree": "B.Tech Electronics and Communication",
            "graduation_year": 2027,
            "cgpa": 8.5,
            "career_interests": "Generative AI, NLP, and Backend Engineering",
            "preferred_job_role": "AI/ML Intern",
            "tech_skills": ["Python", "SQL", "Machine Learning", "Scikit-learn", "Flask"],
            "soft_skills": ["Communication", "Critical Thinking", "Collaboration"],
            "projects": [
                {
                    "title": "Fake News Headline Classifier",
                    "description": "Trained a text classification pipeline using TF-IDF and logistic regression.",
                    "technologies_used": "Python, Scikit-learn, Flask",
                }
            ],
            "certifications": [
                {
                    "name": "Supervised Machine Learning",
                    "issuer": "DeepLearning.AI",
                    "issue_year": "2025",
                }
            ],
        },
    ]

    student_ids = []
    for s in demo_students:
        cur = conn.execute(
            """
            INSERT INTO Students (
                name, email, phone, college_name, department, degree,
                graduation_year, cgpa, career_interests, preferred_job_role, is_demo
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 1)
            """,
            (
                s["name"],
                s["email"],
                s["phone"],
                s["college_name"],
                s["department"],
                s["degree"],
                s["graduation_year"],
                s["cgpa"],
                s["career_interests"],
                s["preferred_job_role"],
            ),
        )
        sid = cur.lastrowid
        student_ids.append(sid)

        conn.execute(
            """
            INSERT INTO Student_Education (student_id, institution, degree, department, graduation_year, cgpa)
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            (sid, s["college_name"], s["degree"], s["department"], s["graduation_year"], s["cgpa"]),
        )

        for skill in s["tech_skills"]:
            conn.execute(
                "INSERT INTO Student_Skills (student_id, skill_name, skill_type, proficiency_level) VALUES (?, ?, 'technical', 'Intermediate')",
                (sid, skill),
            )
        for skill in s["soft_skills"]:
            conn.execute(
                "INSERT INTO Student_Skills (student_id, skill_name, skill_type, proficiency_level) VALUES (?, ?, 'soft', 'Proficient')",
                (sid, skill),
            )
        for proj in s["projects"]:
            conn.execute(
                "INSERT INTO Student_Projects (student_id, title, description, technologies_used) VALUES (?, ?, ?, ?)",
                (sid, proj["title"], proj["description"], proj["technologies_used"]),
            )
        for cert in s["certifications"]:
            conn.execute(
                "INSERT INTO Student_Certifications (student_id, name, issuer, issue_year) VALUES (?, ?, ?, ?)",
                (sid, cert["name"], cert["issuer"], cert["issue_year"]),
            )

    # Seed initial demo AI records for Rahul Sharma (student_ids[0]) & Priya Patel (student_ids[1])
    rahul_id = student_ids[0]
    priya_id = student_ids[1]

    conn.execute(
        """
        INSERT INTO Career_Recommendations (
            student_id, job_role, category, experience_level, compatibility_score,
            reason, required_technical_skills, required_soft_skills, description,
            career_suggestions, is_demo_mode
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 1)
        """,
        (
            rahul_id,
            "Python Developer",
            "Technical",
            "Entry-Level",
            88,
            "[DEMO DATA] Strong foundation in Python, SQL, and web basics (HTML/CSS) aligned with preferred role.",
            json.dumps(["Python", "Django/Flask", "REST APIs", "SQL", "Git", "Unit Testing"]),
            json.dumps(["Communication", "Problem Solving", "Teamwork"]),
            "Develops backend services, APIs, and data-driven applications using Python.",
            json.dumps(["Build 2 REST API projects", "Practice Git workflows", "Apply for Python Internships"]),
        ),
    )
    conn.execute(
        """
        INSERT INTO Career_Recommendations (
            student_id, job_role, category, experience_level, compatibility_score,
            reason, required_technical_skills, required_soft_skills, description,
            career_suggestions, is_demo_mode
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 1)
        """,
        (
            priya_id,
            "Data Analyst",
            "Technical",
            "Entry-Level",
            91,
            "[DEMO DATA] Excellent match with Python, SQL, Pandas, Excel, Statistics, and Power BI.",
            json.dumps(["SQL", "Python", "Pandas", "Power BI/Tableau", "Statistics", "Data Cleaning"]),
            json.dumps(["Analytical Thinking", "Presentation", "Storytelling"]),
            "Transforms raw datasets into actionable business insights and dashboards.",
            json.dumps(["Publish 2 Kaggle EDA notebooks", "Practice SQL window functions"]),
        ),
    )

    conn.execute(
        """
        INSERT INTO Skill_Gap_Analysis (
            student_id, target_role, existing_skills, missing_skills, weak_areas,
            recommended_skills, skill_comparison, gap_percentage, readiness_score,
            score_basis, evaluation_criteria, detailed_report, is_demo_mode
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 1)
        """,
        (
            rahul_id,
            "Python Developer",
            json.dumps(["Python", "SQL", "HTML", "CSS", "Java"]),
            json.dumps(["Django", "REST API", "Git", "Testing"]),
            json.dumps(["Automated Unit Testing", "Backend Framework Architecture"]),
            json.dumps(["Django", "FastAPI/Flask", "Pytest", "Git & GitHub", "Docker Basics"]),
            json.dumps([
                {"skill": "Python", "current_level": 80, "required_level": 85},
                {"skill": "SQL", "current_level": 75, "required_level": 80},
                {"skill": "Django / Flask", "current_level": 20, "required_level": 80},
                {"skill": "REST APIs", "current_level": 25, "required_level": 80},
                {"skill": "Git", "current_level": 30, "required_level": 75},
                {"skill": "Testing", "current_level": 15, "required_level": 70},
            ]),
            44.4,
            55.6,
            "[DEMO DATA] Calculated from 5 matched core skills out of 9 benchmark Python Developer competencies (weighted by backend framework and testing coverage).",
            json.dumps([
                "Core Language & DB (Python, SQL): 2/2 matched",
                "Web Frameworks & APIs (Django, REST API): 0/2 matched",
                "Engineering Practices (Git, Testing): 0/2 matched",
            ]),
            "[DEMO DATA] Rahul has solid fundamentals in Python, SQL, HTML, and CSS, but needs hands-on experience with Django, REST APIs, Git version control, and automated testing to become placement-ready.",
        ),
    )

    roadmap_cur = conn.execute(
        """
        INSERT INTO Learning_Roadmaps (
            student_id, target_role, duration_days, title, summary,
            recommended_projects, learning_resources, is_demo_mode
        ) VALUES (?, ?, ?, ?, ?, ?, ?, 1)
        """,
        (
            rahul_id,
            "Python Developer",
            30,
            "30-Day Python Developer Placement Roadmap",
            "[DEMO DATA] Focused 4-week plan bridging Rahul's gaps in Django, REST APIs, Git, and Testing.",
            json.dumps([
                "RESTful Task Manager API with Django & SQLite",
                "Automated Pytest Suite for Student Management System",
            ]),
            json.dumps([
                "Official Django Documentation",
                "Real Python - REST APIs with Python",
                "Pro Git Book (Free Online)",
            ]),
        ),
    )
    roadmap_id = roadmap_cur.lastrowid
    demo_tasks = [
        (roadmap_id, 1, "Days 1-7", "Python Advanced Concepts & Git", "Master decorators, generators, virtual environments, and Git branching.", "Learning", "completed"),
        (roadmap_id, 2, "Days 8-14", "Django and REST APIs", "Build models, views, serializers, and CRUD endpoints.", "Practice", "pending"),
        (roadmap_id, 3, "Days 15-21", "Database Integration & Testing", "Write parameterized queries, ORM migrations, and Pytest unit tests.", "Practice", "pending"),
        (roadmap_id, 4, "Days 22-30", "Build a Python Capstone Project", "Deploy a complete API-backed Python project with documentation.", "Project", "pending"),
    ]
    for t in demo_tasks:
        conn.execute(
            """
            INSERT INTO Learning_Tasks (roadmap_id, week_number, day_range, title, description, task_type, status)
            VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            t,
        )

    # Seed one completed demo mock interview for Priya Patel so placement readiness & interview charts have real DB data
    iv_cur = conn.execute(
        """
        INSERT INTO Mock_Interviews (student_id, job_role, category, difficulty, status, is_demo_mode)
        VALUES (?, ?, 'Technical', 'Medium', 'completed', 1)
        """,
        (priya_id, "Data Analyst"),
    )
    iv_id = iv_cur.lastrowid
    conn.execute(
        """
        INSERT INTO Interview_Questions (
            interview_id, question_number, question_text, expected_topics,
            candidate_answer, ai_feedback, suggested_answer, score
        ) VALUES (?, 1, ?, ?, ?, ?, ?, ?)
        """,
        (
            iv_id,
            "Explain the difference between WHERE and HAVING clauses in SQL.",
            json.dumps(["Row-level filtering", "Group-level filtering", "GROUP BY"]),
            "WHERE filters rows before grouping, whereas HAVING filters aggregated groups after GROUP BY.",
            "[DEMO DATA] Clear, accurate distinction with proper SQL execution order.",
            "WHERE filters individual rows before GROUP BY executes; HAVING filters grouped/aggregated results after GROUP BY.",
            85.0,
        ),
    )
    conn.execute(
        """
        INSERT INTO Interview_Results (
            interview_id, technical_knowledge_score, communication_score,
            answer_relevance_score, problem_solving_score, confidence_score,
            overall_score, weak_areas, improvement_suggestions, summary
        ) VALUES (?, 84, 86, 88, 80, 82, 84.0, ?, ?, ?)
        """,
        (
            iv_id,
            json.dumps(["Query Optimization", "Edge-case handling"]),
            json.dumps(["Give concrete SQL examples during explanations"]),
            "[DEMO DATA] Strong analytical fundamentals and clear communication.",
        ),
    )
