"""Agency/employer recruiting: hiring requirements, shortlists, email, notifications."""
import uuid
from datetime import datetime

from sqlalchemy import Boolean, DateTime, Float, ForeignKey, Index, Integer, String, Text, UniqueConstraint
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from app.core.db import Base
from app.models.base import Timestamps, UUIDPk


class HiringRequirement(UUIDPk, Timestamps, Base):
    __tablename__ = "hiring_requirements"
    org_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("organizations.id", ondelete="CASCADE"), index=True)
    company_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("companies.id", ondelete="SET NULL"), index=True)
    hr_contact_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("hr_contacts.id", ondelete="SET NULL"), index=True)
    job_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("jobs.id", ondelete="SET NULL"), index=True)  # employer job posting
    title: Mapped[str] = mapped_column(String(300))
    raw_text: Mapped[str] = mapped_column(Text, default="")
    source: Mapped[str] = mapped_column(String(20), default="manual")  # manual | email | employer_portal
    source_email_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("email_messages.id", ondelete="SET NULL"), index=True)
    # Structured (extracted, then user-editable)
    required_skills: Mapped[list] = mapped_column(JSONB, default=list)
    preferred_skills: Mapped[list] = mapped_column(JSONB, default=list)
    min_degree: Mapped[str | None] = mapped_column(String(40))
    fields_of_study: Mapped[list] = mapped_column(JSONB, default=list)
    min_experience_years: Mapped[float | None] = mapped_column(Float)
    max_experience_years: Mapped[float | None] = mapped_column(Float)
    certifications: Mapped[list] = mapped_column(JSONB, default=list)
    locations: Mapped[list] = mapped_column(JSONB, default=list)
    work_mode: Mapped[str | None] = mapped_column(String(20))
    openings: Mapped[int] = mapped_column(Integer, default=1)
    salary_text: Mapped[str | None] = mapped_column(String(200))
    other_criteria: Mapped[list] = mapped_column(JSONB, default=list)
    status: Mapped[str] = mapped_column(String(20), default="open")  # draft | open | on_hold | filled | closed
    deadline: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    created_by: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"), index=True)
    # Employer requirement shared with an agency for sourcing.
    shared_with_org_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("organizations.id", ondelete="SET NULL"), index=True)


class CandidateShortlist(UUIDPk, Timestamps, Base):
    __tablename__ = "candidate_shortlists"
    __table_args__ = (UniqueConstraint("requirement_id", "student_id"),)
    requirement_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("hiring_requirements.id", ondelete="CASCADE"), index=True)
    student_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("students.id", ondelete="CASCADE"), index=True)
    org_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("organizations.id", ondelete="CASCADE"), index=True)
    score: Mapped[float] = mapped_column(Float)
    breakdown: Mapped[dict] = mapped_column(JSONB, default=dict)
    explanation: Mapped[list] = mapped_column(JSONB, default=list)
    mandatory_gaps: Mapped[list] = mapped_column(JSONB, default=list)
    eligible: Mapped[bool] = mapped_column(Boolean, default=True)
    rank: Mapped[int] = mapped_column(Integer, default=0)
    # Pipeline: matched -> agency_review -> consent_requested -> consent_granted -> sent_to_employer
    #   -> employer_review -> interview -> selected | rejected | placed | withdrawn
    status: Mapped[str] = mapped_column(String(30), default="matched")
    consent_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("student_consents.id", ondelete="SET NULL"), index=True)
    employer_feedback: Mapped[str | None] = mapped_column(Text)
    placed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


class EmailAccount(UUIDPk, Timestamps, Base):
    __tablename__ = "email_accounts"
    __table_args__ = (UniqueConstraint("user_id", "email"),)
    user_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    org_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("organizations.id", ondelete="CASCADE"), index=True)
    provider: Mapped[str] = mapped_column(String(20), default="gmail")
    email: Mapped[str] = mapped_column(String(320))
    access_token_enc: Mapped[str | None] = mapped_column(Text)
    refresh_token_enc: Mapped[str | None] = mapped_column(Text)
    token_expires_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    scopes: Mapped[list] = mapped_column(JSONB, default=list)
    status: Mapped[str] = mapped_column(String(20), default="connected")  # connected | revoked | error
    last_sync_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    history_id: Mapped[str | None] = mapped_column(String(60))
    allow_send: Mapped[bool] = mapped_column(Boolean, default=False)


class EmailMessage(UUIDPk, Timestamps, Base):
    __tablename__ = "email_messages"
    __table_args__ = (UniqueConstraint("account_id", "provider_message_id"), Index("ix_email_cat", "org_id", "category"))
    account_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("email_accounts.id", ondelete="CASCADE"), index=True)
    org_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("organizations.id", ondelete="CASCADE"))
    provider_message_id: Mapped[str] = mapped_column(String(200))
    thread_id: Mapped[str | None] = mapped_column(String(200), index=True)
    from_addr: Mapped[str] = mapped_column(String(400))
    to_addr: Mapped[str | None] = mapped_column(Text)
    subject: Mapped[str] = mapped_column(String(1000), default="")
    snippet: Mapped[str | None] = mapped_column(Text)
    body_text: Mapped[str | None] = mapped_column(Text)
    received_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), index=True)
    is_recruitment: Mapped[bool] = mapped_column(Boolean, default=False)
    # new_opportunity | hr_communication | student_application | interview_invitation | shortlisted
    # | rejection | follow_up | general_recruitment | other
    category: Mapped[str] = mapped_column(String(40), default="other")
    confidence: Mapped[float] = mapped_column(Float, default=0)
    summary: Mapped[str | None] = mapped_column(Text)
    extracted: Mapped[dict] = mapped_column(JSONB, default=dict)
    injection_flags: Mapped[list] = mapped_column(JSONB, default=list)
    application_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("applications.id", ondelete="SET NULL"), index=True)
    hr_contact_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("hr_contacts.id", ondelete="SET NULL"), index=True)
    is_read: Mapped[bool] = mapped_column(Boolean, default=False)


class EmailDraft(UUIDPk, Timestamps, Base):
    """Every outbound email is a draft first. Sending requires explicit approval (and student consent
    when candidate data is included)."""

    __tablename__ = "email_drafts"
    org_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("organizations.id", ondelete="CASCADE"), index=True)
    created_by: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"), index=True)
    account_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("email_accounts.id", ondelete="SET NULL"), index=True)
    kind: Mapped[str] = mapped_column(String(30))  # hr_outreach | hr_follow_up | student_notice | reply | follow_up
    to_addr: Mapped[str] = mapped_column(String(1000))
    cc_addr: Mapped[str | None] = mapped_column(String(1000))
    subject: Mapped[str] = mapped_column(String(500))
    body: Mapped[str] = mapped_column(Text)
    in_reply_to_message_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("email_messages.id", ondelete="SET NULL"), index=True)
    requirement_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("hiring_requirements.id", ondelete="SET NULL"), index=True)
    hr_contact_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("hr_contacts.id", ondelete="SET NULL"), index=True)
    student_ids: Mapped[list] = mapped_column(JSONB, default=list)  # candidates whose data is included
    attachments: Mapped[list] = mapped_column(JSONB, default=list)  # [{resume_version_id, filename}]
    # draft | pending_approval | approved | sending | sent | failed | not_configured | cancelled
    status: Mapped[str] = mapped_column(String(20), default="draft")
    approved_by: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"), index=True)
    approved_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    sent_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    send_via: Mapped[str | None] = mapped_column(String(20))  # smtp | gmail
    provider_message_id: Mapped[str | None] = mapped_column(String(200))
    error: Mapped[str | None] = mapped_column(Text)
    template_key: Mapped[str | None] = mapped_column(String(60))


class EmailTemplate(UUIDPk, Timestamps, Base):
    __tablename__ = "email_templates"
    __table_args__ = (UniqueConstraint("org_id", "key"),)
    org_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("organizations.id", ondelete="CASCADE"), index=True)
    key: Mapped[str] = mapped_column(String(60))
    name: Mapped[str] = mapped_column(String(200))
    subject: Mapped[str] = mapped_column(String(500))
    body: Mapped[str] = mapped_column(Text)


class Notification(UUIDPk, Timestamps, Base):
    __tablename__ = "notifications"
    __table_args__ = (Index("ix_notif_user_unread", "user_id", "read_at"),)
    user_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"))
    kind: Mapped[str] = mapped_column(String(40))  # new_job | resume | approval | application | interview | hr | consent | system
    title: Mapped[str] = mapped_column(String(300))
    body: Mapped[str] = mapped_column(Text, default="")
    data: Mapped[dict] = mapped_column(JSONB, default=dict)
    priority: Mapped[str] = mapped_column(String(10), default="normal")  # low | normal | high
    read_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    emailed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    dedupe_key: Mapped[str | None] = mapped_column(String(200), unique=True)
