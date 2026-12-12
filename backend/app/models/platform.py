"""Agent orchestration state, audit, billing, usage, career/interview artifacts."""
import uuid
from datetime import datetime

from sqlalchemy import BigInteger, Boolean, DateTime, Float, ForeignKey, Index, Integer, SmallInteger, String, Text
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from app.core.db import Base
from app.models.base import Timestamps, UUIDPk


class WorkflowRun(UUIDPk, Timestamps, Base):
    """Persistent state for a multi-step agent workflow (survives restarts; resumable after approval)."""

    __tablename__ = "workflow_runs"
    __table_args__ = (Index("ix_wf_status_next", "status", "next_attempt_at"),
                      Index("ix_wf_claim", "status", "priority", "next_attempt_at"))
    workflow: Mapped[str] = mapped_column(String(60), index=True)
    org_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("organizations.id", ondelete="CASCADE"), index=True)
    user_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"), index=True)
    subject_type: Mapped[str | None] = mapped_column(String(40))
    subject_id: Mapped[str | None] = mapped_column(String(60), index=True)
    idempotency_key: Mapped[str | None] = mapped_column(String(200), unique=True)
    # queued | running | waiting_approval | completed | failed | cancelled
    status: Mapped[str] = mapped_column(String(20), default="queued", index=True)
    current_step: Mapped[int] = mapped_column(Integer, default=0)
    # 0 = interactive (a user is waiting on it), 5 = background batch. Lower is claimed first.
    priority: Mapped[int] = mapped_column(SmallInteger, default=5, server_default="5")
    steps: Mapped[list] = mapped_column(JSONB, default=list)  # [{name, agent, status, started, finished, error}]
    context: Mapped[dict] = mapped_column(JSONB, default=dict)
    attempts: Mapped[int] = mapped_column(Integer, default=0)
    max_attempts: Mapped[int] = mapped_column(Integer, default=3)
    next_attempt_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    locked_by: Mapped[str | None] = mapped_column(String(100))
    locked_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    error: Mapped[str | None] = mapped_column(Text)
    approval_request: Mapped[dict] = mapped_column(JSONB, default=dict)
    finished_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


class AgentExecution(UUIDPk, Base):
    __tablename__ = "agent_executions"
    __table_args__ = (Index("ix_exec_agent_started", "agent", "started_at"),)
    agent: Mapped[str] = mapped_column(String(60))
    action: Mapped[str] = mapped_column(String(80))
    workflow_run_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("workflow_runs.id", ondelete="SET NULL"), index=True)
    org_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("organizations.id", ondelete="CASCADE"), index=True)
    user_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"), index=True)
    status: Mapped[str] = mapped_column(String(20))  # running | succeeded | failed
    input_summary: Mapped[dict] = mapped_column(JSONB, default=dict)
    output_summary: Mapped[dict] = mapped_column(JSONB, default=dict)
    error: Mapped[str | None] = mapped_column(Text)
    method: Mapped[str] = mapped_column(String(20), default="rules")  # rules | llm | hybrid
    llm_input_tokens: Mapped[int] = mapped_column(Integer, default=0)
    llm_output_tokens: Mapped[int] = mapped_column(Integer, default=0)
    started_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    finished_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    duration_ms: Mapped[int | None] = mapped_column(Integer)


class AgentConfig(Base):
    """Admin-controllable per-agent switches (enable/disable, LLM use, permissions)."""

    __tablename__ = "agent_configs"
    agent: Mapped[str] = mapped_column(String(60), primary_key=True)
    enabled: Mapped[bool] = mapped_column(Boolean, default=True)
    use_llm: Mapped[bool] = mapped_column(Boolean, default=True)
    settings: Mapped[dict] = mapped_column(JSONB, default=dict)
    updated_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


class AuditLog(UUIDPk, Base):
    __tablename__ = "audit_logs"
    __table_args__ = (Index("ix_audit_org_at", "org_id", "at"),)
    at: Mapped[datetime] = mapped_column(DateTime(timezone=True), index=True)
    actor_user_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"), index=True)
    actor_agent: Mapped[str | None] = mapped_column(String(60))
    org_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("organizations.id", ondelete="SET NULL"))
    action: Mapped[str] = mapped_column(String(80), index=True)
    target_type: Mapped[str | None] = mapped_column(String(40))
    target_id: Mapped[str | None] = mapped_column(String(60))
    ip: Mapped[str | None] = mapped_column(String(64))
    detail: Mapped[dict] = mapped_column(JSONB, default=dict)


class SubscriptionPlan(UUIDPk, Timestamps, Base):
    __tablename__ = "subscription_plans"
    code: Mapped[str] = mapped_column(String(60), unique=True)
    name: Mapped[str] = mapped_column(String(120))
    audience: Mapped[str] = mapped_column(String(20))  # student | agency | employer | enterprise
    price_minor: Mapped[int] = mapped_column(Integer, default=0)  # paise / cents
    currency: Mapped[str] = mapped_column(String(3), default="INR")
    interval: Mapped[str] = mapped_column(String(10), default="month")
    ai_credits: Mapped[int] = mapped_column(Integer, default=0)  # per period
    limits: Mapped[dict] = mapped_column(JSONB, default=dict)  # {resumes, optimizations, students, requirements, seats}
    features: Mapped[list] = mapped_column(JSONB, default=list)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    sort_order: Mapped[int] = mapped_column(Integer, default=0)


class Subscription(UUIDPk, Timestamps, Base):
    __tablename__ = "subscriptions"
    org_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("organizations.id", ondelete="CASCADE"), unique=True)
    plan_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("subscription_plans.id"), index=True)
    status: Mapped[str] = mapped_column(String(20), default="active")  # active | past_due | cancelled | pending_payment
    current_period_start: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    current_period_end: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    credits_remaining: Mapped[int] = mapped_column(Integer, default=0)
    cancel_at_period_end: Mapped[bool] = mapped_column(Boolean, default=False)


class Payment(UUIDPk, Timestamps, Base):
    __tablename__ = "payments"
    org_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("organizations.id", ondelete="CASCADE"), index=True)
    plan_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("subscription_plans.id"), index=True)
    provider: Mapped[str] = mapped_column(String(20), default="razorpay")
    provider_order_id: Mapped[str | None] = mapped_column(String(100), unique=True)
    provider_payment_id: Mapped[str | None] = mapped_column(String(100))
    amount_minor: Mapped[int] = mapped_column(BigInteger)
    currency: Mapped[str] = mapped_column(String(3))
    status: Mapped[str] = mapped_column(String(20), default="created")  # created | paid | failed | refunded
    raw: Mapped[dict] = mapped_column(JSONB, default=dict)


class APIUsage(UUIDPk, Base):
    __tablename__ = "api_usage"
    __table_args__ = (Index("ix_usage_org_at", "org_id", "at"),)
    at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    org_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("organizations.id", ondelete="CASCADE"))
    user_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"), index=True)
    kind: Mapped[str] = mapped_column(String(40))  # llm | embedding | resume_parse | optimization | job_source | email
    agent: Mapped[str | None] = mapped_column(String(60))
    units: Mapped[int] = mapped_column(Integer, default=1)
    credits: Mapped[int] = mapped_column(Integer, default=0)
    input_tokens: Mapped[int] = mapped_column(Integer, default=0)
    output_tokens: Mapped[int] = mapped_column(Integer, default=0)
    cost_usd: Mapped[float] = mapped_column(Float, default=0)


class CareerReport(UUIDPk, Timestamps, Base):
    __tablename__ = "career_reports"
    student_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("students.id", ondelete="CASCADE"), index=True)
    content: Mapped[dict] = mapped_column(JSONB, default=dict)
    method: Mapped[str] = mapped_column(String(20), default="rules")


class InterviewPrepSession(UUIDPk, Timestamps, Base):
    __tablename__ = "interview_prep_sessions"
    student_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("students.id", ondelete="CASCADE"), index=True)
    job_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("jobs.id", ondelete="SET NULL"), index=True)
    title: Mapped[str] = mapped_column(String(300))
    questions: Mapped[list] = mapped_column(JSONB, default=list)  # [{id, type, question, skill, guidance}]
    answers: Mapped[dict] = mapped_column(JSONB, default=dict)  # {question_id: {answer, evaluation}}
    readiness_score: Mapped[float | None] = mapped_column(Float)
    method: Mapped[str] = mapped_column(String(20), default="rules")
    status: Mapped[str] = mapped_column(String(20), default="in_progress")
