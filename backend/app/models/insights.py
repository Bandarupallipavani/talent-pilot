"""Interview playbooks (crowd-sourced interview experiences) and rejection debriefs."""
import uuid
from datetime import date, datetime

from sqlalchemy import Date, DateTime, ForeignKey, SmallInteger, String, Text, UniqueConstraint
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from app.core.db import Base
from app.models.base import Timestamps, UUIDPk


class InterviewReport(UUIDPk, Timestamps, Base):
    """One student's account of an interview process: the rounds, topics, questions and tips. Reports are shown to
    other students only inside a company playbook, never with the author's name, and free text is scrubbed of emails,
    phone numbers and links before it is stored."""

    __tablename__ = "interview_reports"
    __table_args__ = (UniqueConstraint("student_id", "interview_id", name="uq_interview_report_interview"),)
    student_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("students.id", ondelete="CASCADE"), index=True)
    interview_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("interviews.id", ondelete="SET NULL"), index=True)
    application_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("applications.id", ondelete="SET NULL"), index=True)
    company_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("companies.id", ondelete="SET NULL"), index=True)
    company_name: Mapped[str] = mapped_column(String(200))
    company_norm: Mapped[str] = mapped_column(String(200), index=True)
    role_title: Mapped[str] = mapped_column(String(200))
    level: Mapped[str] = mapped_column(String(20), default="fresher")  # internship | fresher | experienced
    interviewed_on: Mapped[date] = mapped_column(Date)  # first day of the month: only the month is kept
    mode: Mapped[str] = mapped_column(String(20), default="online")  # online | onsite | campus | mixed
    outcome: Mapped[str] = mapped_column(String(20), default="waiting")  # selected | rejected | waiting | withdrew
    difficulty: Mapped[int] = mapped_column(SmallInteger, default=3)  # 1 (easy) .. 5 (very hard)
    rounds: Mapped[list] = mapped_column(JSONB, default=list)  # [{kind, name, duration_minutes, topics[], questions[], notes}]
    tips: Mapped[str | None] = mapped_column(Text)
    status: Mapped[str] = mapped_column(String(20), default="published")  # published | hidden | flagged
    flags: Mapped[list] = mapped_column(JSONB, default=list)


class RejectionDebrief(UUIDPk, Timestamps, Base):
    """A rule-based estimate of why an application was probably rejected, and what to do about it. Employers rarely
    say why, so every reason carries its evidence and a confidence, and the student can add what they were told."""

    __tablename__ = "rejection_debriefs"
    application_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("applications.id", ondelete="CASCADE"), unique=True)
    student_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("students.id", ondelete="CASCADE"), index=True)
    stage: Mapped[str] = mapped_column(String(30))  # screening | assessment | interview | final
    reasons: Mapped[list] = mapped_column(JSONB, default=list)  # [{code, title, detail, confidence, evidence[]}]
    plan: Mapped[list] = mapped_column(JSONB, default=list)  # [{code, title, detail, link, action}]
    inputs: Mapped[dict] = mapped_column(JSONB, default=dict)
    employer_reason: Mapped[str | None] = mapped_column(Text)
    version: Mapped[int] = mapped_column(SmallInteger, default=1)
    seen_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
