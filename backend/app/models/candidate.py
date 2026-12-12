"""Students, structured candidate profiles, resumes, consent."""
import uuid
from datetime import date, datetime

from pgvector.sqlalchemy import Vector
from sqlalchemy import (
    Boolean,
    Date,
    DateTime,
    Float,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.db import Base
from app.models.base import EMBED_DIM, Timestamps, UUIDPk


class Student(UUIDPk, Timestamps, Base):
    __tablename__ = "students"
    user_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), unique=True)
    org_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("organizations.id", ondelete="CASCADE"), index=True)
    # Agency that manages this student (requires the student's consent to share data externally).
    agency_org_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("organizations.id", ondelete="SET NULL"), index=True
    )
    phone: Mapped[str | None] = mapped_column(String(40))
    location: Mapped[str | None] = mapped_column(String(200))
    linkedin_url: Mapped[str | None] = mapped_column(String(300))
    github_url: Mapped[str | None] = mapped_column(String(300))
    portfolio_url: Mapped[str | None] = mapped_column(String(300))
    # Job preferences: titles, locations, work_modes, employment_types, industries, company_types,
    # min_salary, currency, experience_level (fresher|experienced), posted_within_days.
    preferences: Mapped[dict] = mapped_column(JSONB, default=dict)
    # Academic details used for eligibility cut-offs: cgpa, percentage_10, percentage_12, ug_percentage,
    # active_backlogs, backlog_history, graduation_year, branch, gap_years. Entered by the student.
    academics: Mapped[dict] = mapped_column(JSONB, default=dict, server_default="{}")
    auto_prepare_applications: Mapped[bool] = mapped_column(Boolean, default=False)
    placement_status: Mapped[str] = mapped_column(String(30), default="searching")  # searching|placed|paused

    user = relationship("User", lazy="joined")
    profile: Mapped["CandidateProfile | None"] = relationship(back_populates="student", uselist=False, lazy="selectin")


class CandidateProfile(UUIDPk, Timestamps, Base):
    __tablename__ = "candidate_profiles"
    __table_args__ = (Index("ix_profiles_embedding_hnsw", "embedding", postgresql_using="hnsw",
                            postgresql_ops={"embedding": "vector_cosine_ops"}),)
    student_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("students.id", ondelete="CASCADE"), unique=True)
    source_resume_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("resumes.id", ondelete="SET NULL"), index=True)
    full_name: Mapped[str | None] = mapped_column(String(200))
    email: Mapped[str | None] = mapped_column(String(320))
    phone: Mapped[str | None] = mapped_column(String(40))
    location: Mapped[str | None] = mapped_column(String(200))
    headline: Mapped[str | None] = mapped_column(String(300))
    summary: Mapped[str | None] = mapped_column(Text)
    total_experience_months: Mapped[int] = mapped_column(Integer, default=0)
    highest_degree: Mapped[str | None] = mapped_column(String(40))  # normalized: diploma|bachelor|master|phd
    preferred_titles: Mapped[list] = mapped_column(JSONB, default=list)
    career_interests: Mapped[list] = mapped_column(JSONB, default=list)
    soft_skills: Mapped[list] = mapped_column(JSONB, default=list)
    links: Mapped[dict] = mapped_column(JSONB, default=dict)
    missing_sections: Mapped[list] = mapped_column(JSONB, default=list)
    completeness: Mapped[int] = mapped_column(Integer, default=0)
    extraction_method: Mapped[str] = mapped_column(String(20), default="rules")  # rules | llm
    embedding = mapped_column(Vector(EMBED_DIM), nullable=True)

    student: Mapped[Student] = relationship(back_populates="profile")
    education: Mapped[list["Education"]] = relationship(cascade="all, delete-orphan", lazy="selectin")
    skills: Mapped[list["StudentSkill"]] = relationship(cascade="all, delete-orphan", lazy="selectin")
    certifications: Mapped[list["Certification"]] = relationship(cascade="all, delete-orphan", lazy="selectin")
    projects: Mapped[list["Project"]] = relationship(cascade="all, delete-orphan", lazy="selectin")
    experiences: Mapped[list["Experience"]] = relationship(cascade="all, delete-orphan", lazy="selectin")


class Education(UUIDPk, Base):
    __tablename__ = "education"
    profile_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("candidate_profiles.id", ondelete="CASCADE"), index=True)
    institution: Mapped[str | None] = mapped_column(String(300))
    degree: Mapped[str | None] = mapped_column(String(200))
    degree_level: Mapped[str | None] = mapped_column(String(40))
    field: Mapped[str | None] = mapped_column(String(200))
    start_year: Mapped[int | None] = mapped_column(Integer)
    end_year: Mapped[int | None] = mapped_column(Integer)
    grade: Mapped[str | None] = mapped_column(String(40))


class StudentSkill(UUIDPk, Base):
    __tablename__ = "student_skills"
    __table_args__ = (UniqueConstraint("profile_id", "skill"),)
    profile_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("candidate_profiles.id", ondelete="CASCADE"), index=True)
    skill: Mapped[str] = mapped_column(String(100), index=True)  # canonical skill name
    category: Mapped[str] = mapped_column(String(40), default="technical")
    # Evidence: where in the resume the skill appears (skills section, project, experience...).
    evidence: Mapped[list] = mapped_column(JSONB, default=list)
    source: Mapped[str] = mapped_column(String(20), default="resume")  # resume | user


class Certification(UUIDPk, Base):
    __tablename__ = "certifications"
    profile_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("candidate_profiles.id", ondelete="CASCADE"), index=True)
    name: Mapped[str] = mapped_column(String(300))
    issuer: Mapped[str | None] = mapped_column(String(200))
    year: Mapped[int | None] = mapped_column(Integer)


class Project(UUIDPk, Base):
    __tablename__ = "projects"
    profile_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("candidate_profiles.id", ondelete="CASCADE"), index=True)
    name: Mapped[str] = mapped_column(String(300))
    description: Mapped[str | None] = mapped_column(Text)
    technologies: Mapped[list] = mapped_column(JSONB, default=list)
    url: Mapped[str | None] = mapped_column(String(300))


class Experience(UUIDPk, Base):
    __tablename__ = "experiences"
    profile_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("candidate_profiles.id", ondelete="CASCADE"), index=True)
    company: Mapped[str | None] = mapped_column(String(200))
    title: Mapped[str | None] = mapped_column(String(200))
    kind: Mapped[str] = mapped_column(String(20), default="job")  # job | internship
    start: Mapped[date | None] = mapped_column(Date)
    end: Mapped[date | None] = mapped_column(Date)
    is_current: Mapped[bool] = mapped_column(Boolean, default=False)
    months: Mapped[int] = mapped_column(Integer, default=0)
    bullets: Mapped[list] = mapped_column(JSONB, default=list)


class Resume(UUIDPk, Timestamps, Base):
    __tablename__ = "resumes"
    __table_args__ = (UniqueConstraint("student_id", "sha256"),)
    student_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("students.id", ondelete="CASCADE"), index=True)
    filename: Mapped[str] = mapped_column(String(300))
    storage_key: Mapped[str] = mapped_column(String(500))
    mime_type: Mapped[str] = mapped_column(String(120))
    size_bytes: Mapped[int] = mapped_column(Integer)
    sha256: Mapped[str] = mapped_column(String(64))
    status: Mapped[str] = mapped_column(String(20), default="uploaded")  # uploaded|scanning|parsed|failed|rejected
    scan_result: Mapped[str | None] = mapped_column(String(200))
    parsed_text: Mapped[str | None] = mapped_column(Text)
    sections: Mapped[dict] = mapped_column(JSONB, default=dict)
    error: Mapped[str | None] = mapped_column(Text)
    is_primary: Mapped[bool] = mapped_column(Boolean, default=False)
    label: Mapped[str | None] = mapped_column(String(120))


class ResumeVersion(UUIDPk, Timestamps, Base):
    """A generated (job-specific or general) resume document built from the candidate profile."""

    __tablename__ = "resume_versions"
    __table_args__ = (Index("ix_resume_versions_student_job", "student_id", "job_id"),)
    student_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("students.id", ondelete="CASCADE"), index=True)
    resume_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("resumes.id", ondelete="SET NULL"), index=True)
    job_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("jobs.id", ondelete="SET NULL"), index=True)
    version_no: Mapped[int] = mapped_column(Integer, default=1)
    title: Mapped[str] = mapped_column(String(300))
    content: Mapped[dict] = mapped_column(JSONB, default=dict)  # structured resume document
    changes: Mapped[list] = mapped_column(JSONB, default=list)  # human-readable change log
    ats_before: Mapped[float | None] = mapped_column(Float)
    ats_after: Mapped[float | None] = mapped_column(Float)
    pdf_key: Mapped[str | None] = mapped_column(String(500))
    docx_key: Mapped[str | None] = mapped_column(String(500))
    method: Mapped[str] = mapped_column(String(20), default="rules")


class StudentConsent(UUIDPk, Timestamps, Base):
    """Explicit, revocable consent from a student. Required before profile/resume leaves the student's tenant."""

    __tablename__ = "student_consents"
    __table_args__ = (Index("ix_consent_lookup", "student_id", "scope", "grantee_org_id"),)
    student_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("students.id", ondelete="CASCADE"), index=True)
    grantee_org_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("organizations.id", ondelete="CASCADE"), index=True)
    # scope: agency_management | share_with_employer | email_send | gmail_read | auto_monitoring
    scope: Mapped[str] = mapped_column(String(40))
    company_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("companies.id", ondelete="SET NULL"), index=True)
    requirement_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("hiring_requirements.id", ondelete="SET NULL"), index=True)
    status: Mapped[str] = mapped_column(String(20), default="pending")  # pending | granted | denied | revoked
    purpose: Mapped[str] = mapped_column(Text)
    requested_by: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"), index=True)
    decided_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    expires_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


class JobMonitor(UUIDPk, Timestamps, Base):
    __tablename__ = "job_monitors"
    student_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("students.id", ondelete="CASCADE"), unique=True)
    enabled: Mapped[bool] = mapped_column(Boolean, default=True)
    frequency_minutes: Mapped[int] = mapped_column(Integer, default=60)
    min_match_score: Mapped[int] = mapped_column(Integer, default=60)
    next_run_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), index=True)
    last_run_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    last_result: Mapped[dict] = mapped_column(JSONB, default=dict)
