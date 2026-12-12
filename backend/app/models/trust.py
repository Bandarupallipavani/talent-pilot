"""Offer letters a student is weighing, and verifiable skill evidence issued from InterviewForge results."""
import uuid
from datetime import datetime

from sqlalchemy import Boolean, DateTime, ForeignKey, SmallInteger, String, Text, UniqueConstraint
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from app.core.db import Base
from app.models.base import Timestamps, UUIDPk


class Offer(UUIDPk, Timestamps, Base):
    """An offer letter the student uploaded or pasted, with its rule-based analysis. The letter text is encrypted at
    rest (it holds salary and personal details); only the analysis is stored in the clear."""

    __tablename__ = "offers"
    student_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("students.id", ondelete="CASCADE"), index=True)
    company_name: Mapped[str | None] = mapped_column(String(200))
    role_title: Mapped[str | None] = mapped_column(String(200))
    source: Mapped[str] = mapped_column(String(10), default="text")  # upload | text
    filename: Mapped[str | None] = mapped_column(String(200))
    text_enc: Mapped[str] = mapped_column(Text)
    analysis: Mapped[dict] = mapped_column(JSONB, default=dict)
    analyzer_version: Mapped[int] = mapped_column(SmallInteger, default=0)
    # considering | accepted | declined
    status: Mapped[str] = mapped_column(String(20), default="considering")


class StudentDeadline(UUIDPk, Timestamps, Base):
    """A date the student added to their deadline radar (a test, a campus drive, a document to submit…). Dates the
    platform already knows (application deadlines, interviews, offer accept-by dates) are derived, not stored here."""

    __tablename__ = "student_deadlines"
    student_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("students.id", ondelete="CASCADE"), index=True)
    title: Mapped[str] = mapped_column(String(300))
    # application | test | interview | drive | offer | document | other
    kind: Mapped[str] = mapped_column(String(20), default="other")
    due_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), index=True)
    all_day: Mapped[bool] = mapped_column(Boolean, default=False)
    notes: Mapped[str | None] = mapped_column(Text)
    link: Mapped[str | None] = mapped_column(String(800))
    job_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("jobs.id", ondelete="SET NULL"), index=True)
    done_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


class SkillEvidence(UUIDPk, Timestamps, Base):
    """A signed record of one completed InterviewForge assessment. TalentPilot fetches the result from InterviewForge
    server-to-server (the student never supplies the numbers), signs the payload with its Ed25519 key, and anyone can
    check it at /verify/<id> or offline with the published public key. Employers see it only when the student shares
    it and their consent to share their profile is live; revoking keeps the row so the verify page can say so."""

    __tablename__ = "skill_evidence"
    __table_args__ = (UniqueConstraint("student_id", "forge_session_id"),)
    student_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("students.id", ondelete="CASCADE"), index=True)
    forge_session_id: Mapped[str] = mapped_column(String(64))
    payload: Mapped[dict] = mapped_column(JSONB)
    signature: Mapped[str] = mapped_column(String(200))
    key_id: Mapped[str] = mapped_column(String(32))
    shared_with_employers: Mapped[bool] = mapped_column(Boolean, default=False)
    revoked_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
