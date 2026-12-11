"""Synthetic TEST-ONLY resume fixtures (fictional person). Never used as application data."""
import io

from docx import Document
from reportlab.lib.pagesizes import A4
from reportlab.pdfgen import canvas

RESUME_LINES = [
    "Aarav Test Candidate",
    "Hyderabad, India | aarav.test@example.com | +91 98765 43210",
    "linkedin.com/in/aarav-test | github.com/aarav-test",
    "",
    "SUMMARY",
    "Final-year Computer Science student passionate about backend development and machine learning.",
    "",
    "EDUCATION",
    "B.Tech in Computer Science and Engineering, Example Institute of Technology, Hyderabad   2022 - 2026",
    "CGPA: 8.7/10",
    "",
    "Intermediate (MPC), Example Junior College   2020 - 2022",
    "",
    "SKILLS",
    "Languages: Python, Java, JavaScript, SQL, C",
    "Frameworks: FastAPI, Django, React, Node.js",
    "Tools: Git, Docker, PostgreSQL, MongoDB, Linux, Postman",
    "Concepts: Data Structures and Algorithms, OOP, REST APIs, DBMS, Machine Learning",
    "",
    "EXPERIENCE",
    "Software Engineering Intern | Example Labs Pvt Ltd   May 2025 - Jul 2025",
    "• Built REST APIs in FastAPI serving 2,000 daily users with PostgreSQL.",
    "• Reduced API latency by 35% by adding Redis caching.",
    "• Wrote unit tests with Pytest, raising coverage to 80%.",
    "",
    "PROJECTS",
    "Campus Placement Portal",
    "• Full-stack portal built with React, Node.js and MongoDB for 500+ students.",
    "",
    "Resume Classifier",
    "• NLP model using scikit-learn to classify resumes into 12 job categories with 91% accuracy.",
    "",
    "CERTIFICATIONS",
    "AWS Certified Cloud Practitioner - Amazon Web Services 2025",
    "Python for Data Science - NPTEL 2024",
    "",
    "ACHIEVEMENTS",
    "Top 5% in college coding contest; team lead for hackathon project.",
]


def resume_docx_bytes() -> bytes:
    doc = Document()
    for line in RESUME_LINES:
        doc.add_paragraph(line)
    buf = io.BytesIO()
    doc.save(buf)
    return buf.getvalue()


def resume_pdf_bytes() -> bytes:
    buf = io.BytesIO()
    c = canvas.Canvas(buf, pagesize=A4)
    y = 800
    for line in RESUME_LINES:
        c.setFont("Helvetica", 10)
        c.drawString(40, y, line)
        y -= 14
        if y < 40:
            c.showPage()
            y = 800
    c.save()
    return buf.getvalue()


JD_TEXT = """Junior Python Developer (Fresher)
Location: Hyderabad (Hybrid)

About the role
We are hiring freshers / 0-1 years of experience to build backend services.

Requirements
• Bachelor's degree in Computer Science or related field
• Strong knowledge of Python and FastAPI or Django
• Experience with PostgreSQL and REST APIs
• Familiarity with Git and Docker

Nice to have
• Experience with Kubernetes and AWS
• Exposure to Redis

Responsibilities
• Design and build REST APIs
• Write unit tests and participate in code reviews
"""
