PRAGMA foreign_keys = ON;

-- 1. Students
CREATE TABLE IF NOT EXISTS Students (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL,
    email TEXT NOT NULL UNIQUE,
    phone TEXT NOT NULL,
    college_name TEXT NOT NULL,
    department TEXT NOT NULL,
    degree TEXT NOT NULL,
    graduation_year INTEGER NOT NULL,
    cgpa REAL NOT NULL CHECK(cgpa >= 0.0 AND cgpa <= 10.0),
    career_interests TEXT DEFAULT '',
    preferred_job_role TEXT DEFAULT '',
    is_demo INTEGER DEFAULT 0,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- 2. Student_Skills
CREATE TABLE IF NOT EXISTS Student_Skills (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    student_id INTEGER NOT NULL,
    skill_name TEXT NOT NULL,
    skill_type TEXT NOT NULL CHECK(skill_type IN ('technical', 'soft')),
    proficiency_level TEXT DEFAULT 'Intermediate',
    FOREIGN KEY (student_id) REFERENCES Students(id) ON DELETE CASCADE
);

-- 3. Student_Education
CREATE TABLE IF NOT EXISTS Student_Education (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    student_id INTEGER NOT NULL,
    institution TEXT NOT NULL,
    degree TEXT NOT NULL,
    department TEXT NOT NULL,
    graduation_year INTEGER NOT NULL,
    cgpa REAL NOT NULL,
    FOREIGN KEY (student_id) REFERENCES Students(id) ON DELETE CASCADE
);

-- 4. Student_Projects
CREATE TABLE IF NOT EXISTS Student_Projects (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    student_id INTEGER NOT NULL,
    title TEXT NOT NULL,
    description TEXT DEFAULT '',
    technologies_used TEXT DEFAULT '',
    FOREIGN KEY (student_id) REFERENCES Students(id) ON DELETE CASCADE
);

-- 5. Student_Certifications
CREATE TABLE IF NOT EXISTS Student_Certifications (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    student_id INTEGER NOT NULL,
    name TEXT NOT NULL,
    issuer TEXT DEFAULT '',
    issue_year TEXT DEFAULT '',
    FOREIGN KEY (student_id) REFERENCES Students(id) ON DELETE CASCADE
);

-- 6. Career_Recommendations
CREATE TABLE IF NOT EXISTS Career_Recommendations (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    student_id INTEGER NOT NULL,
    job_role TEXT NOT NULL,
    category TEXT DEFAULT 'Technical',
    experience_level TEXT DEFAULT 'Entry-Level',
    compatibility_score INTEGER NOT NULL CHECK(compatibility_score >= 0 AND compatibility_score <= 100),
    reason TEXT NOT NULL,
    required_technical_skills TEXT DEFAULT '[]',
    required_soft_skills TEXT DEFAULT '[]',
    description TEXT DEFAULT '',
    career_suggestions TEXT DEFAULT '[]',
    is_demo_mode INTEGER DEFAULT 0,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (student_id) REFERENCES Students(id) ON DELETE CASCADE
);

-- 7. Skill_Gap_Analysis
CREATE TABLE IF NOT EXISTS Skill_Gap_Analysis (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    student_id INTEGER NOT NULL,
    target_role TEXT NOT NULL,
    existing_skills TEXT DEFAULT '[]',
    missing_skills TEXT DEFAULT '[]',
    weak_areas TEXT DEFAULT '[]',
    recommended_skills TEXT DEFAULT '[]',
    skill_comparison TEXT DEFAULT '[]',
    gap_percentage REAL NOT NULL,
    readiness_score REAL NOT NULL,
    score_basis TEXT NOT NULL,
    evaluation_criteria TEXT DEFAULT '[]',
    detailed_report TEXT NOT NULL,
    is_demo_mode INTEGER DEFAULT 0,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (student_id) REFERENCES Students(id) ON DELETE CASCADE
);

-- 8. Learning_Roadmaps
CREATE TABLE IF NOT EXISTS Learning_Roadmaps (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    student_id INTEGER NOT NULL,
    target_role TEXT NOT NULL,
    duration_days INTEGER NOT NULL CHECK(duration_days IN (30, 60, 90)),
    title TEXT NOT NULL,
    summary TEXT DEFAULT '',
    recommended_projects TEXT DEFAULT '[]',
    learning_resources TEXT DEFAULT '[]',
    is_demo_mode INTEGER DEFAULT 0,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (student_id) REFERENCES Students(id) ON DELETE CASCADE
);

-- 9. Learning_Tasks
CREATE TABLE IF NOT EXISTS Learning_Tasks (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    roadmap_id INTEGER NOT NULL,
    week_number INTEGER NOT NULL,
    day_range TEXT DEFAULT '',
    title TEXT NOT NULL,
    description TEXT DEFAULT '',
    task_type TEXT DEFAULT 'Learning',
    status TEXT NOT NULL DEFAULT 'pending' CHECK(status IN ('pending', 'completed')),
    completed_at TIMESTAMP,
    FOREIGN KEY (roadmap_id) REFERENCES Learning_Roadmaps(id) ON DELETE CASCADE
);

-- 10. Resumes
CREATE TABLE IF NOT EXISTS Resumes (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    student_id INTEGER NOT NULL,
    target_role TEXT NOT NULL,
    professional_summary TEXT NOT NULL,
    improved_projects TEXT DEFAULT '[]',
    improved_skills TEXT DEFAULT '{}',
    suggested_keywords TEXT DEFAULT '[]',
    ats_checklist TEXT DEFAULT '[]',
    missing_info_prompts TEXT DEFAULT '[]',
    pdf_path TEXT DEFAULT '',
    is_demo_mode INTEGER DEFAULT 0,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (student_id) REFERENCES Students(id) ON DELETE CASCADE
);

-- 11. Mock_Interviews
CREATE TABLE IF NOT EXISTS Mock_Interviews (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    student_id INTEGER NOT NULL,
    job_role TEXT NOT NULL,
    category TEXT NOT NULL CHECK(category IN ('Technical', 'HR', 'General')),
    difficulty TEXT NOT NULL CHECK(difficulty IN ('Easy', 'Medium', 'Hard')),
    status TEXT NOT NULL DEFAULT 'in_progress' CHECK(status IN ('in_progress', 'completed')),
    is_demo_mode INTEGER DEFAULT 0,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (student_id) REFERENCES Students(id) ON DELETE CASCADE
);

-- 12. Interview_Questions
CREATE TABLE IF NOT EXISTS Interview_Questions (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    interview_id INTEGER NOT NULL,
    question_number INTEGER NOT NULL,
    question_text TEXT NOT NULL,
    expected_topics TEXT DEFAULT '[]',
    candidate_answer TEXT DEFAULT '',
    ai_feedback TEXT DEFAULT '',
    suggested_answer TEXT DEFAULT '',
    score REAL DEFAULT 0.0,
    FOREIGN KEY (interview_id) REFERENCES Mock_Interviews(id) ON DELETE CASCADE
);

-- 13. Interview_Results
CREATE TABLE IF NOT EXISTS Interview_Results (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    interview_id INTEGER NOT NULL UNIQUE,
    technical_knowledge_score REAL NOT NULL,
    communication_score REAL NOT NULL,
    answer_relevance_score REAL NOT NULL,
    problem_solving_score REAL NOT NULL,
    confidence_score REAL NOT NULL,
    overall_score REAL NOT NULL,
    weak_areas TEXT DEFAULT '[]',
    improvement_suggestions TEXT DEFAULT '[]',
    summary TEXT NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (interview_id) REFERENCES Mock_Interviews(id) ON DELETE CASCADE
);
