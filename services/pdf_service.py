import os
from datetime import datetime
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import inch
from reportlab.platypus import HRFlowable, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle
from config import Config


def _safe_filename(prefix, name, ext="pdf"):
    clean = "".join(c if c.isalnum() else "_" for c in name).strip("_")
    ts = datetime.now().strftime("%Y%m%d_%H%M%S")
    return f"{prefix}_{clean}_{ts}.{ext}"


def generate_resume_pdf(profile, resume_data):
    """Generate a clean, ATS-friendly PDF resume using ReportLab."""
    os.makedirs(Config.GENERATED_RESUMES_FOLDER, exist_ok=True)
    filename = _safe_filename("Resume", profile["name"])
    filepath = os.path.join(Config.GENERATED_RESUMES_FOLDER, filename)

    doc = SimpleDocTemplate(
        filepath,
        pagesize=A4,
        leftMargin=0.65 * inch,
        rightMargin=0.65 * inch,
        topMargin=0.55 * inch,
        bottomMargin=0.55 * inch,
    )
    styles = getSampleStyleSheet()
    navy = colors.HexColor("#0F172A")
    accent = colors.HexColor("#4F46E5")
    muted = colors.HexColor("#475569")

    name_style = ParagraphStyle("Name", parent=styles["Heading1"], fontSize=20, textColor=navy, spaceAfter=4)
    contact_style = ParagraphStyle("Contact", parent=styles["Normal"], fontSize=9.5, textColor=muted, spaceAfter=10)
    section_style = ParagraphStyle("Section", parent=styles["Heading2"], fontSize=11.5, textColor=accent, spaceBefore=10, spaceAfter=4)
    body_style = ParagraphStyle("Body", parent=styles["Normal"], fontSize=10, leading=14, textColor=colors.HexColor("#1E293B"))
    bold_style = ParagraphStyle("BoldItem", parent=body_style, fontName="Helvetica-Bold", spaceAfter=2)

    story = []
    story.append(Paragraph(profile["name"], name_style))
    contact_line = f"{profile['email']}  |  {profile['phone']}  |  {profile['college_name']}"
    story.append(Paragraph(contact_line, contact_style))
    story.append(HRFlowable(width="100%", thickness=1.2, color=accent, spaceAfter=8))

    # Professional Summary
    story.append(Paragraph("PROFESSIONAL SUMMARY", section_style))
    story.append(Paragraph(resume_data.get("professional_summary", ""), body_style))

    # Education (Verified)
    story.append(Paragraph("EDUCATION", section_style))
    for edu in profile.get("education", []):
        story.append(Paragraph(f"{edu['degree']} — {edu['department']}", bold_style))
        story.append(Paragraph(f"{edu['institution']} | Graduation: {edu['graduation_year']} | CGPA: {edu['cgpa']}/10.0", body_style))

    # Skills (Verified)
    story.append(Paragraph("SKILLS", section_style))
    skills_obj = resume_data.get("improved_skills", {})
    tech_list = skills_obj.get("technical") or [s["skill_name"] for s in profile.get("technical_skills", [])]
    soft_list = skills_obj.get("soft") or [s["skill_name"] for s in profile.get("soft_skills", [])]
    if tech_list:
        story.append(Paragraph(f"<b>Technical Skills:</b> {', '.join(tech_list)}", body_style))
    if soft_list:
        story.append(Paragraph(f"<b>Soft Skills:</b> {', '.join(soft_list)}", body_style))

    # Projects (Verified + AI polished wording)
    improved_projects = resume_data.get("improved_projects", [])
    if improved_projects:
        story.append(Paragraph("PROJECTS", section_style))
        for proj in improved_projects:
            title = proj.get("verified_title", "Project")
            tech_used = proj.get("verified_technologies", "")
            header = f"{title} ({tech_used})" if tech_used else title
            story.append(Paragraph(header, bold_style))
            story.append(Paragraph(f"• {proj.get('suggested_description', '')}", body_style))
            story.append(Spacer(1, 4))

    # Certifications (Verified)
    certs = profile.get("certifications", [])
    if certs:
        story.append(Paragraph("CERTIFICATIONS", section_style))
        for c in certs:
            story.append(Paragraph(f"• {c['name']} — {c.get('issuer', '')} ({c.get('issue_year', '')})", body_style))

    doc.build(story)
    return filepath, filename


def generate_roadmap_pdf(student_name, roadmap, tasks):
    """Generate a downloadable PDF report for a student's learning roadmap."""
    os.makedirs(Config.GENERATED_REPORTS_FOLDER, exist_ok=True)
    filename = _safe_filename("Roadmap", student_name)
    filepath = os.path.join(Config.GENERATED_REPORTS_FOLDER, filename)

    doc = SimpleDocTemplate(filepath, pagesize=A4, leftMargin=0.6 * inch, rightMargin=0.6 * inch)
    styles = getSampleStyleSheet()
    navy = colors.HexColor("#0F172A")
    accent = colors.HexColor("#4F46E5")

    story = [
        Paragraph(roadmap["title"], ParagraphStyle("T", parent=styles["Heading1"], fontSize=16, textColor=navy)),
        Paragraph(f"Student: {student_name} | Target Role: {roadmap['target_role']} | Duration: {roadmap['duration_days']} Days", styles["Normal"]),
        Spacer(1, 8),
        Paragraph(roadmap.get("summary", ""), styles["Normal"]),
        Spacer(1, 12),
    ]

    table_data = [["Week", "Days", "Task", "Type", "Status"]]
    for t in tasks:
        table_data.append([
            f"Week {t['week_number']}",
            t.get("day_range", ""),
            t["title"],
            t.get("task_type", "Learning"),
            t["status"].capitalize(),
        ])

    tbl = Table(table_data, colWidths=[0.7 * inch, 0.9 * inch, 3.0 * inch, 0.9 * inch, 0.9 * inch])
    tbl.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), navy),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
        ("FONTSIZE", (0, 0), (-1, -1), 9),
        ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#CBD5E1")),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#F8FAFC")]),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
    ]))
    story.append(tbl)
    doc.build(story)
    return filepath, filename


def generate_analytics_pdf(report_data):
    """Generate a placement department analytics PDF report."""
    os.makedirs(Config.GENERATED_REPORTS_FOLDER, exist_ok=True)
    filename = _safe_filename("CareerCompass_Analytics", "Department")
    filepath = os.path.join(Config.GENERATED_REPORTS_FOLDER, filename)

    doc = SimpleDocTemplate(filepath, pagesize=A4, leftMargin=0.6 * inch, rightMargin=0.6 * inch)
    styles = getSampleStyleSheet()
    navy = colors.HexColor("#0F172A")

    story = [
        Paragraph("CareerCompass — Placement Analytics Report", ParagraphStyle("H", parent=styles["Heading1"], fontSize=18, textColor=navy)),
        Paragraph(f"Generated on: {datetime.now().strftime('%Y-%m-%d %H:%M')}", styles["Normal"]),
        Spacer(1, 12),
    ]

    ov = report_data["overview"]
    kpi_table = Table([
        ["Metric", "Value"],
        ["Total Students", str(ov["total_students"])],
        ["Students Analyzed", str(ov["students_analyzed"])],
        ["Resumes Generated", str(ov["resumes_generated"])],
        ["Completed Mock Interviews", str(ov["completed_interviews"])],
        ["Average Interview Score", f"{ov['avg_interview_score']}%"],
        ["Roadmap Task Completion", f"{ov['roadmap_completion_pct']}%"],
    ], colWidths=[3.5 * inch, 2.5 * inch])
    kpi_table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), navy),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
        ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#CBD5E1")),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#F8FAFC")]),
    ]))
    story.append(kpi_table)
    story.append(Spacer(1, 14))

    if report_data["top_roles"]:
        story.append(Paragraph("Most Recommended Job Roles", styles["Heading2"]))
        role_rows = [["Job Role", "Recommendations Count"]] + [
            [r["job_role"], str(r["count"])] for r in report_data["top_roles"]
        ]
        rt = Table(role_rows, colWidths=[3.5 * inch, 2.5 * inch])
        rt.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#4F46E5")),
            ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
            ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#CBD5E1")),
        ]))
        story.append(rt)

    doc.build(story)
    return filepath, filename
