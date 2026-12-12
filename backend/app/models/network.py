"""Connected accounts (LinkedIn, GitHub), the student's own professional network, and referral requests."""
import uuid
from datetime import date, datetime

from sqlalchemy import Date, DateTime, ForeignKey, Index, String, Text, UniqueConstraint
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from app.core.db import Base
from app.models.base import Timestamps, UUIDPk


class ConnectedAccount(UUIDPk, Timestamps, Base):
    """An external account a user linked with OAuth. Tokens are encrypted at rest (Fernet, ENCRYPTION_KEY)."""

    __tablename__ = "connected_accounts"
    __table_args__ = (UniqueConstraint("user_id", "provider"),)
    user_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    provider: Mapped[str] = mapped_column(String(20))  # linkedin | github
    provider_user_id: Mapped[str] = mapped_column(String(120))
    username: Mapped[str | None] = mapped_column(String(120))  # GitHub login
    display_name: Mapped[str | None] = mapped_column(String(200))
    email: Mapped[str | None] = mapped_column(String(320))
    avatar_url: Mapped[str | None] = mapped_column(String(500))
    profile_url: Mapped[str | None] = mapped_column(String(500))
    access_token_enc: Mapped[str | None] = mapped_column(Text)
    token_expires_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    scopes: Mapped[list] = mapped_column(JSONB, default=list)
    status: Mapped[str] = mapped_column(String(20), default="connected")  # connected | revoked | error
    last_sync_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    # Provider-specific results, e.g. the GitHub code analysis used by the Learning agent.
    data: Mapped[dict] = mapped_column(JSONB, default=dict)


class NetworkContact(UUIDPk, Timestamps, Base):
    """Someone in the student's own network: imported from the student's LinkedIn data export, or added by hand."""

    __tablename__ = "network_contacts"
    __table_args__ = (UniqueConstraint("student_id", "dedupe_key"), Index("ix_contacts_company", "student_id", "company_norm"))
    student_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("students.id", ondelete="CASCADE"), index=True)
    org_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("organizations.id", ondelete="CASCADE"), index=True)
    source: Mapped[str] = mapped_column(String(30), default="linkedin_export")  # linkedin_export | manual
    dedupe_key: Mapped[str] = mapped_column(String(400))
    full_name: Mapped[str] = mapped_column(String(200))
    company: Mapped[str | None] = mapped_column(String(200))
    company_norm: Mapped[str | None] = mapped_column(String(200))
    position: Mapped[str | None] = mapped_column(String(300))
    profile_url: Mapped[str | None] = mapped_column(String(500))
    # A connection's email is only in the export when they chose to share it; encrypted at rest.
    email_enc: Mapped[str | None] = mapped_column(Text)
    connected_on: Mapped[date | None] = mapped_column(Date)
    relationship_note: Mapped[str | None] = mapped_column(String(300))  # e.g. "college senior", "ex-colleague"
    do_not_contact: Mapped[bool] = mapped_column(default=False)


class ReferralRequest(UUIDPk, Timestamps, Base):
    """A referral request the Referral agent drafted. Nothing is sent without the student's approval; on LinkedIn the
    student sends it themselves (LinkedIn offers no messaging API to apps)."""

    __tablename__ = "referral_requests"
    __table_args__ = (UniqueConstraint("student_id", "contact_id", "job_id"),)
    student_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("students.id", ondelete="CASCADE"), index=True)
    org_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("organizations.id", ondelete="CASCADE"), index=True)
    contact_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("network_contacts.id", ondelete="CASCADE"), index=True)
    job_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("jobs.id", ondelete="CASCADE"), index=True)
    channel: Mapped[str] = mapped_column(String(20), default="linkedin")  # linkedin | email
    subject: Mapped[str | None] = mapped_column(String(300))
    message: Mapped[str] = mapped_column(Text)
    # draft | approved | sent | replied | referred | declined | cancelled
    status: Mapped[str] = mapped_column(String(20), default="draft")
    reasons: Mapped[list] = mapped_column(JSONB, default=list)  # why the agent picked this contact
    approved_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    sent_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    follow_up_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    follow_ups: Mapped[int] = mapped_column(default=0)
    email_draft_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("email_drafts.id", ondelete="SET NULL"), index=True)
    method: Mapped[str] = mapped_column(String(10), default="rules")  # rules | llm
    # Every message version and status change: [{at, event, message?}]
    history: Mapped[list] = mapped_column(JSONB, default=list)
