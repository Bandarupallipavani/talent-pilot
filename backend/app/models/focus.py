"""Focus mode: a student's self-set prep schedule, the phone that enforces it, and the log of what happened."""
import uuid
from datetime import datetime

from sqlalchemy import Boolean, DateTime, ForeignKey, Integer, String, Text, UniqueConstraint
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from app.core.db import Base
from app.models.base import Timestamps, UUIDPk


class FocusPlan(UUIDPk, Timestamps, Base):
    """One per student. The student sets every value; nobody else can change it."""
    __tablename__ = "focus_plans"
    student_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("students.id", ondelete="CASCADE"), unique=True)
    enabled: Mapped[bool] = mapped_column(Boolean, default=False)
    timezone: Mapped[str] = mapped_column(String(64), default="Asia/Kolkata")
    # [{"days": [0..6] (Mon=0), "start": "HH:MM", "end": "HH:MM"}] in the plan's timezone; end may be "24:00".
    windows: Mapped[list] = mapped_column(JSONB, default=list)
    # What unlocks the phone for the rest of the day (all active requirements must be met).
    require_plan_tasks: Mapped[bool] = mapped_column(Boolean, default=True)
    min_dsa_problems: Mapped[int] = mapped_column(Integer, default=2)
    min_study_minutes: Mapped[int] = mapped_column(Integer, default=0)
    # Apps that stay usable during prep windows, chosen on the phone: [{"package": "...", "label": "..."}].
    allowed_apps: Mapped[list] = mapped_column(JSONB, default=list)
    emergency_minutes: Mapped[int] = mapped_column(Integer, default=15)


class FocusDevice(UUIDPk, Timestamps, Base):
    """A paired phone. Only a SHA-256 of its token is stored; the token is accepted by /focus/device/* and nothing else."""
    __tablename__ = "focus_devices"
    student_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("students.id", ondelete="CASCADE"), index=True)
    token_hash: Mapped[str] = mapped_column(String(64), unique=True)
    label: Mapped[str] = mapped_column(String(120), default="Android phone")
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    last_seen_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    revoked_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    # Reported by the phone on every check-in: is the app-blocking service switched on in Android settings?
    blocking_active: Mapped[bool | None] = mapped_column(Boolean)
    app_version: Mapped[str | None] = mapped_column(String(40))


class FocusEvent(UUIDPk, Base):
    """What happened: emergency unlocks (with the student's reason), protection switched off/on, settings changes."""
    __tablename__ = "focus_events"
    __table_args__ = (UniqueConstraint("device_id", "client_id", name="uq_focus_event_client"),)
    student_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("students.id", ondelete="CASCADE"), index=True)
    device_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("focus_devices.id", ondelete="SET NULL"))
    client_id: Mapped[str | None] = mapped_column(String(64))  # the phone's id for the event, so retries don't duplicate it
    kind: Mapped[str] = mapped_column(String(40))
    reason: Mapped[str | None] = mapped_column(Text)
    minutes: Mapped[int | None] = mapped_column(Integer)
    detail: Mapped[dict] = mapped_column(JSONB, default=dict)
    occurred_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
