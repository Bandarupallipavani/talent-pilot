"""Jobs, sources, requirements, matches, ATS analyses, applications, interviews."""
import uuid
from datetime import datetime

from pgvector.sqlalchemy import Vector
from sqlalchemy import (
    Boolean,
    DateTime,
    Float,
    ForeignKey,
    Index,
    Integer,
    SmallInteger,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.db import Base
from app.models.base import EMBED_DIM, Timestamps, UUIDPk


class JobSource(UUIDPk, Timestamps, Base):
    """An authorized job source. kind: greenhouse | lever | remotive | arbeitnow | linkedin | employer."""

    __tablename__ = "job_sources"
    __table_args__ = (UniqueConstraint("kind", "identifier"),)
    kind: Mapped[str] = mapped_column(String(30), index=True)
    identifier: Mapped[str] = mapped_column(String(200))  # board token / company slug / 'all'
    display_name: Mapped[str] = mapped_column(String(200))
    enabled: Mapped[bool] = mapped_column(Boolean, default=True)
    license_note: Mapped[str | None] = mapped_column(Text)
    min_interval_minutes: Mapped[int] = mapped_column(Integer, default=60)
    last_run_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    last_status: Mapped[str | None] = mapped_column(String(30))
    last_error: Mapped[str | None] = mapped_column(Text)
    last_stats: Mapped[dict] = mapped_column(JSONB, default=dict)
    config: Mapped[dict] = mapped_column(JSONB, default=dict)


class Job(UUIDPk, Timestamps, Base):
    __tablename__ = "jobs"
    __table_args__ = (
        UniqueConstraint("source_kind", "external_id", name="uq_job_source_external"),
        Index("ix_jobs_active_posted", "is_active", "posted_at"),
        # Declared here (created in migration 38c2fce35d0c) so autogenerate never proposes dropping them.
        Index("ix_jobs_embedding_hnsw", "embedding", postgresql_using="hnsw", postgresql_ops={"embedding": "vector_cosine_ops"}),
        Index("ix_jobs_title_trgm", "title", postgresql_using="gin", postgresql_ops={"title": "gin_trgm_ops"}),
        Index("ix_jobs_company_trgm", "company_name", postgresql_using="gin", postgresql_ops={"company_name": "gin_trgm_ops"}),
    )
    source_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("job_sources.id", ondelete="SET NULL"), index=True)
    source_kind: Mapped[str] = mapped_column(String(30))
    external_id: Mapped[str] = mapped_column(String(200))
    company_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("companies.id", ondelete="SET NULL"), index=True)
    company_name: Mapped[str] = mapped_column(String(200))
    # Employer-posted jobs are owned by the employer org; source jobs are global (NULL).
    owner_org_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("organizations.id", ondelete="CASCADE"), index=True)
    title: Mapped[str] = mapped_column(String(300), index=True)
    department: Mapped[str | None] = mapped_column(String(200))
    location: Mapped[str | None] = mapped_column(String(300))
    country: Mapped[str | None] = mapped_column(String(80))
    work_mode: Mapped[str | None] = mapped_column(String(20))  # remote | hybrid | onsite
    employment_type: Mapped[str | None] = mapped_column(String(30))  # full_time|part_time|internship|contract
    experience_level: Mapped[str | None] = mapped_column(String(20))  # fresher|junior|mid|senior|lead
    experience_min_years: Mapped[float | None] = mapped_column(Float)
    experience_max_years: Mapped[float | None] = mapped_column(Float)
    salary_min: Mapped[float | None] = mapped_column(Float)
    salary_max: Mapped[float | None] = mapped_column(Float)
    salary_currency: Mapped[str | None] = mapped_column(String(10))
    salary_text: Mapped[str | None] = mapped_column(String(200))
    description_text: Mapped[str] = mapped_column(Text, default="")
    url: Mapped[str] = mapped_column(String(800))
    apply_url: Mapped[str | None] = mapped_column(String(800))
    apply_method: Mapped[str] = mapped_column(String(30), default="external_manual")  # external_manual | platform
    posted_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), index=True)
    first_seen_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    last_seen_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    expires_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    content_hash: Mapped[str] = mapped_column(String(64), index=True)  # cross-source duplicate detection
    duplicate_of_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("jobs.id", ondelete="SET NULL"), index=True)
    tags: Mapped[list] = mapped_column(JSONB, default=list)
    analyzed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    analyzer_version: Mapped[int] = mapped_column(SmallInteger, default=0, server_default="0")
    embedding = mapped_column(Vector(EMBED_DIM), nullable=True)

    requirement: Mapped["JobRequirement | None"] = relationship(uselist=False, lazy="selectin", cascade="all, delete-orphan")
    skills: Mapped[list["JobSkill"]] = relationship(lazy="selectin", cascade="all, delete-orphan")


class JobRequirement(UUIDPk, Timestamps, Base):
    __tablename__ = "job_requirements"
    job_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("jobs.id", ondelete="CASCADE"), unique=True)
    education: Mapped[dict] = mapped_column(JSONB, default=dict)  # {min_level, fields[], text}
    experience: Mapped[dict] = mapped_column(JSONB, default=dict)  # {min_years, max_years, text}
    responsibilities: Mapped[list] = mapped_column(JSONB, default=list)
    certifications: Mapped[list] = mapped_column(JSONB, default=list)
    eligibility: Mapped[list] = mapped_column(JSONB, default=list)
    keywords: Mapped[list] = mapped_column(JSONB, default=list)  # ATS keywords ranked by weight
    # Parsed CGPA / percentage / backlog / batch / branch / gap cut-offs (services.eligibility.parse_criteria).
    academic_criteria: Mapped[dict] = mapped_column(JSONB, default=dict, server_default="{}")
    method: Mapped[str] = mapped_column(String(20), default="rules")


class JobSkill(UUIDPk, Base):
    __tablename__ = "job_skills"
    __table_args__ = (UniqueConstraint("job_id", "skill"),)
    job_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("jobs.id", ondelete="CASCADE"), index=True)
    skill: Mapped[str] = mapped_column(String(100), index=True)
    importance: Mapped[str] = mapped_column(String(20))  # required | preferred
    mentions: Mapped[int] = mapped_column(Integer, default=1)


class JobMatch(UUIDPk, Timestamps, Base):
    __tablename__ = "job_matches"
    __table_args__ = (UniqueConstraint("student_id", "job_id"), Index("ix_match_student_score", "student_id", "overall"))
    student_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("students.id", ondelete="CASCADE"))
    job_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("jobs.id", ondelete="CASCADE"), index=True)
    overall: Mapped[float] = mapped_column(Float)
    skills_score: Mapped[float] = mapped_column(Float)
    education_score: Mapped[float] = mapped_column(Float)
    experience_score: Mapped[float] = mapped_column(Float)
    semantic_score: Mapped[float | None] = mapped_column(Float)
    preference_score: Mapped[float] = mapped_column(Float, default=100)
    matched_skills: Mapped[list] = mapped_column(JSONB, default=list)
    missing_required: Mapped[list] = mapped_column(JSONB, default=list)
    missing_preferred: Mapped[list] = mapped_column(JSONB, default=list)
    mandatory_gaps: Mapped[list] = mapped_column(JSONB, default=list)
    eligible: Mapped[bool] = mapped_column(Boolean, default=True)
    recommendation: Mapped[str] = mapped_column(String(30))  # strong_match | good_match | stretch | not_suitable
    explanation: Mapped[list] = mapped_column(JSONB, default=list)
    status: Mapped[str] = mapped_column(String(20), default="new")  # new | saved | dismissed | notified
    notified_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))

    job: Mapped[Job] = relationship(lazy="joined")


class ATSAnalysis(UUIDPk, Timestamps, Base):
    __tablename__ = "ats_analyses"
    student_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("students.id", ondelete="CASCADE"), index=True)
    job_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("jobs.id", ondelete="SET NULL"), index=True)
    resume_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("resumes.id", ondelete="SET NULL"), index=True)
    resume_version_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("resume_versions.id", ondelete="SET NULL"), index=True)
    before: Mapped[dict] = mapped_column(JSONB, default=dict)  # {overall, keyword, skills, education, experience, formatting}
    after: Mapped[dict] = mapped_column(JSONB, default=dict)
    keyword_report: Mapped[dict] = mapped_column(JSONB, default=dict)  # matched / missing_supported / missing_unsupported
    suggestions: Mapped[list] = mapped_column(JSONB, default=list)
    method: Mapped[str] = mapped_column(String(20), default="rules")


class Application(UUIDPk, Timestamps, Base):
    __tablename__ = "applications"
    __table_args__ = (UniqueConstraint("student_id", "job_id"), Index("ix_app_status", "student_id", "status"))
    student_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("students.id", ondelete="CASCADE"))
    job_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("jobs.id", ondelete="CASCADE"), index=True)
    resume_version_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("resume_versions.id", ondelete="SET NULL"), index=True)
    # Stages: discovered, analyzed, resume_optimized, awaiting_approval, prepared, applied, under_review,
    # shortlisted, interview_scheduled, selected, rejected, offer_received, joined, withdrawn
    status: Mapped[str] = mapped_column(String(30), default="discovered")
    approval_status: Mapped[str] = mapped_column(String(20), default="not_requested")  # not_requested|pending|approved|declined
    approved_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    cover_letter: Mapped[str | None] = mapped_column(Text)
    answers: Mapped[list] = mapped_column(JSONB, default=list)  # [{question, answer}]
    eligibility: Mapped[dict] = mapped_column(JSONB, default=dict)
    missing_info: Mapped[list] = mapped_column(JSONB, default=list)
    # Structure of the employer's real application form (ATS kind, fetched_at, captcha, field count), when it could be read.
    form_schema: Mapped[dict] = mapped_column(JSONB, default=dict, server_default="{}")
    submission_method: Mapped[str | None] = mapped_column(String(30))  # guided_manual | platform_api | employer_portal
    submitted_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    confirmation_ref: Mapped[str | None] = mapped_column(String(300))  # entered/attached by the student, never invented
    deadline: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    notes: Mapped[str | None] = mapped_column(Text)

    job: Mapped[Job] = relationship(lazy="joined")


class ApplicationHistory(UUIDPk, Base):
    __tablename__ = "application_history"
    application_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("applications.id", ondelete="CASCADE"), index=True)
    from_status: Mapped[str | None] = mapped_column(String(30))
    to_status: Mapped[str] = mapped_column(String(30))
    actor_user_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"), index=True)
    actor_agent: Mapped[str | None] = mapped_column(String(60))
    note: Mapped[str | None] = mapped_column(Text)
    at: Mapped[datetime] = mapped_column(DateTime(timezone=True))


class Interview(UUIDPk, Timestamps, Base):
    __tablename__ = "interviews"
    student_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("students.id", ondelete="CASCADE"), index=True)
    application_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("applications.id", ondelete="SET NULL"), index=True)
    shortlist_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("candidate_shortlists.id", ondelete="SET NULL"), index=True)
    company_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("companies.id", ondelete="SET NULL"), index=True)
    # Tenant that coordinates this interview (agency/employer) — students always see their own.
    org_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("organizations.id", ondelete="CASCADE"), index=True)
    title: Mapped[str] = mapped_column(String(300))
    round_name: Mapped[str | None] = mapped_column(String(120))
    scheduled_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), index=True)
    duration_minutes: Mapped[int] = mapped_column(Integer, default=60)
    mode: Mapped[str] = mapped_column(String(20), default="online")  # online | onsite | phone
    location: Mapped[str | None] = mapped_column(String(500))
    status: Mapped[str] = mapped_column(String(20), default="scheduled")  # scheduled|completed|cancelled|no_show
    outcome: Mapped[str | None] = mapped_column(String(30))
    notes: Mapped[str | None] = mapped_column(Text)
    reminder_sent_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
