import uuid
from datetime import UTC, datetime, timedelta
from typing import Literal

import httpx
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy import case, func, select, text
from sqlalchemy.ext.asyncio import AsyncSession

from app.agents import orchestrator
from app.agents.base import REGISTRY
from app.api.common import paginate, row
from app.core.config import settings
from app.core.db import get_db
from app.core.deps import Principal, require_role
from app.core.redis import get_redis
from app.models import (
    AgentConfig,
    AgentExecution,
    APIUsage,
    AuditLog,
    Employer,
    Job,
    JobSource,
    Notification,
    Organization,
    Payment,
    Student,
    Subscription,
    SubscriptionPlan,
    User,
    WorkflowRun,
)
from app.services import github, gmail, linkedin, llm, mailer, payments
from app.services.events import audit, notify
from app.services.sources.connectors import FETCHERS, LICENSE_NOTES

router = APIRouter(prefix="/admin", tags=["admin"])
Admin = Depends(require_role("super_admin"))


@router.get("/overview")
async def overview(p: Principal = Admin, db: AsyncSession = Depends(get_db)):
    users = dict((await db.execute(select(User.role, func.count()).where(User.deleted_at.is_(None)).group_by(User.role))).all())
    orgs = dict((await db.execute(select(Organization.kind, func.count()).group_by(Organization.kind))).all())
    jobs_active = (await db.execute(select(func.count()).select_from(Job).where(Job.is_active.is_(True)))).scalar_one()
    jobs_total = (await db.execute(select(func.count()).select_from(Job))).scalar_one()
    wf = dict((await db.execute(select(WorkflowRun.status, func.count()).group_by(WorkflowRun.status))).all())
    since = datetime.now(UTC) - timedelta(days=1)
    ex = (await db.execute(select(func.count(), func.count().filter(AgentExecution.status == "failed"))
                           .where(AgentExecution.started_at >= since))).one()
    revenue = (await db.execute(select(func.coalesce(func.sum(Payment.amount_minor), 0)).where(Payment.status == "paid"))).scalar_one()
    signups = (await db.execute(select(func.date_trunc("day", User.created_at).label("d"), func.count())
                                .where(User.created_at >= datetime.now(UTC) - timedelta(days=30)).group_by("d").order_by("d"))).all()
    return {"users": users, "organizations": orgs, "jobs_active": jobs_active, "jobs_total": jobs_total, "workflows": wf,
            "executions_24h": ex[0], "failures_24h": ex[1], "revenue_minor_total": int(revenue),
            "signups_30d": [{"date": d.date().isoformat(), "count": c} for d, c in signups]}


@router.get("/health")
async def health(p: Principal = Admin, db: AsyncSession = Depends(get_db)):
    out = {}
    try:
        await db.execute(text("select 1"))
        out["database"] = "ok"
    except Exception as e:
        out["database"] = f"error: {e}"
    try:
        await get_redis().ping()
        hb = await get_redis().get("worker:heartbeat")
        out["redis"] = "ok"
        out["worker_heartbeat"] = hb
        out["worker"] = "ok" if hb and datetime.fromisoformat(hb) > datetime.now(UTC) - timedelta(minutes=3) else "stale_or_down"
    except Exception as e:
        out["redis"] = f"error: {e}"
    queue = (await db.execute(select(func.count()).select_from(WorkflowRun).where(WorkflowRun.status == "queued"))).scalar_one()
    out["queue_depth"] = queue
    # "Credentials set" only means keys are present; it is not proof the integration works end to end.
    unverified = "credentials set (not verified)"
    out["integrations"] = {
        "llm_claude": unverified if llm.available() else "not_configured (deterministic engines active)",
        "embeddings_local": settings.embedding_model or "disabled",
        "gmail_oauth": unverified if gmail.configured() else "not_configured",
        "smtp": unverified if mailer.configured() else "not_configured",
        "razorpay": unverified if payments.configured() else "not_configured",
        "clamav": f"{settings.clamav_address} (not verified)" if settings.clamav_address else "not_configured (structural scan only)",
        "linkedin_oidc": (unverified if linkedin.configured() else "not_configured")
                         + " (identity only; connections come from the student's data export, messages are sent by the student)",
        "github_oauth": unverified if github.configured() else "not_configured (students can link a username, unverified)",
        "github_api_token": unverified if settings.github_token else "not_set (unauthenticated GitHub API: 60 requests/hour)",
        "interviewforge": await _forge_health(),
        # Background push (app closed) has no sender/service worker yet, so it is never reported as operational.
        "web_push_vapid": "not_implemented (in-app + browser notifications while the app is open)",
    }
    return out


async def _forge_health() -> str:
    """The practice area is a separate service: report what a live probe shows, not just whether a secret is set."""
    if not settings.forge_sso_secret:
        return "not_configured (FORGE_SSO_SECRET)"
    try:
        async with httpx.AsyncClient(timeout=3) as c:
            r = await c.get(f"{settings.forge_url.rstrip('/')}/api/health")
        d = r.json()
        return "ok (reachable; SSO not verified)" if r.status_code == 200 and d.get("db") else f"unhealthy ({r.status_code})"
    except (httpx.HTTPError, ValueError) as e:
        return f"unreachable ({type(e).__name__})"


# ------------------------------------------------------------------ users & orgs
@router.get("/users")
async def users(q: str | None = None, role: str | None = None, page: int = 1, size: int = 25, p: Principal = Admin, db: AsyncSession = Depends(get_db)):
    qy = select(User).where(User.deleted_at.is_(None))
    if q:
        qy = qy.where(User.email.ilike(f"%{q}%") | User.full_name.ilike(f"%{q}%"))
    if role:
        qy = qy.where(User.role == role)
    return await paginate(db, qy.order_by(User.created_at.desc()), page, size,
                          mapper=lambda u: row(u, exclude={"notification_prefs"}, include={"org_name": u.org.name if u.org else None}))


class UserPatch(BaseModel):
    is_active: bool | None = None
    role: Literal["student", "agency_admin", "recruiter", "employer", "super_admin"] | None = None


@router.patch("/users/{uid}")
async def patch_user(uid: uuid.UUID, body: UserPatch, p: Principal = Admin, db: AsyncSession = Depends(get_db)):
    u = await db.get(User, uid)
    if not u:
        raise HTTPException(404, "User not found")
    if u.id == p.id and body.is_active is False:
        raise HTTPException(400, "You cannot deactivate yourself")
    if body.is_active is not None:
        u.is_active = body.is_active
        u.token_version += 1
    if body.role and body.role != u.role:
        if (u.role == "student") != (body.role == "student"):
            raise HTTPException(400, "Cannot convert between student and organization roles")
        u.role = body.role
    await audit(db, "admin.user_updated", actor_user_id=p.id, target_type="user", target_id=uid, **body.model_dump(exclude_unset=True))
    return row(u, exclude={"notification_prefs"})


@router.get("/organizations")
async def organizations(kind: str | None = None, page: int = 1, size: int = 25, p: Principal = Admin, db: AsyncSession = Depends(get_db)):
    qy = select(Organization)
    if kind:
        qy = qy.where(Organization.kind == kind)
    res = await paginate(db, qy.order_by(Organization.created_at.desc()), page, size)
    for o in res["items"]:
        oid = uuid.UUID(o["id"])
        o["members"] = (await db.execute(select(func.count()).select_from(User).where(User.org_id == oid))).scalar_one()
        o["managed_students"] = (await db.execute(select(func.count()).select_from(Student).where(Student.agency_org_id == oid))).scalar_one() if o["kind"] == "agency" else None
        sub = (await db.execute(select(Subscription, SubscriptionPlan.name).join(SubscriptionPlan).where(Subscription.org_id == oid))).first()
        o["plan"] = sub[1] if sub else None
        emp = (await db.execute(select(Employer.verified).where(Employer.org_id == oid))).scalar_one_or_none() if o["kind"] == "employer" else None
        o["employer_verified"] = emp
    return res


class OrgPatch(BaseModel):
    is_active: bool | None = None
    employer_verified: bool | None = None


@router.patch("/organizations/{oid}")
async def patch_org(oid: uuid.UUID, body: OrgPatch, p: Principal = Admin, db: AsyncSession = Depends(get_db)):
    o = await db.get(Organization, oid)
    if not o:
        raise HTTPException(404, "Organization not found")
    if body.is_active is not None:
        if o.id == p.org_id and not body.is_active:
            raise HTTPException(400, "You cannot deactivate your own organization")
        o.is_active = body.is_active
        for u in (await db.execute(select(User).where(User.org_id == oid))).scalars():
            u.is_active = o.is_active
            u.token_version += 1
    if body.employer_verified is not None:
        emp = (await db.execute(select(Employer).where(Employer.org_id == oid))).scalar_one_or_none()
        if not emp:
            raise HTTPException(400, "Only employer organizations can be verified")
        emp.verified = body.employer_verified
    await audit(db, "admin.org_updated", actor_user_id=p.id, target_type="organization", target_id=oid, **body.model_dump(exclude_unset=True))
    out = row(o)
    emp = (await db.execute(select(Employer).where(Employer.org_id == oid))).scalar_one_or_none()
    return {**out, "employer_verified": emp.verified if emp else None}


# ------------------------------------------------------------------ agents & workflows
@router.get("/agents")
async def agents(p: Principal = Admin, db: AsyncSession = Depends(get_db)):
    since = datetime.now(UTC) - timedelta(days=7)
    stats = {a: (n, f, d, t) for a, n, f, d, t in (await db.execute(
        select(AgentExecution.agent, func.count(), func.count().filter(AgentExecution.status == "failed"),
               func.avg(AgentExecution.duration_ms), func.sum(AgentExecution.llm_input_tokens + AgentExecution.llm_output_tokens))
        .where(AgentExecution.started_at >= since).group_by(AgentExecution.agent))).all()}
    cfgs = {c.agent: c for c in (await db.execute(select(AgentConfig))).scalars()}
    out = []
    for key, spec in REGISTRY.items():
        n, f, d, t = stats.get(key, (0, 0, None, 0))
        c = cfgs.get(key)
        out.append({"key": key, "name": spec.name, "description": spec.description, "tools": spec.tools, "permissions": spec.permissions,
                    "human_approval": spec.human_approval, "enabled": c.enabled if c else True, "use_llm": c.use_llm if c else True,
                    "llm_available": llm.available(), "runs_7d": n, "failures_7d": f, "avg_ms": round(d) if d else None,
                    "success_rate": round(100 * (n - f) / n, 1) if n else None, "tokens_7d": int(t or 0)})
    return out


class AgentPatch(BaseModel):
    enabled: bool | None = None
    use_llm: bool | None = None


@router.patch("/agents/{key}")
async def patch_agent(key: str, body: AgentPatch, p: Principal = Admin, db: AsyncSession = Depends(get_db)):
    if key not in REGISTRY:
        raise HTTPException(404, "Unknown agent")
    c = await db.get(AgentConfig, key) or AgentConfig(agent=key, settings={})
    db.add(c)
    for k, v in body.model_dump(exclude_unset=True).items():
        setattr(c, k, v)
    c.updated_at = datetime.now(UTC)
    await audit(db, "admin.agent_config", actor_user_id=p.id, target_type="agent", target_id=key, **body.model_dump(exclude_unset=True))
    return {"agent": key, "enabled": c.enabled, "use_llm": c.use_llm}


@router.get("/executions")
async def executions(agent: str | None = None, status: str | None = None, page: int = 1, size: int = 50, p: Principal = Admin,
                     db: AsyncSession = Depends(get_db)):
    qy = select(AgentExecution)
    if agent:
        qy = qy.where(AgentExecution.agent == agent)
    if status:
        qy = qy.where(AgentExecution.status == status)
    return await paginate(db, qy.order_by(AgentExecution.started_at.desc()), page, size)


@router.get("/workflows")
async def workflows(status: str | None = None, workflow: str | None = None, page: int = 1, size: int = 50, p: Principal = Admin,
                    db: AsyncSession = Depends(get_db)):
    qy = select(WorkflowRun)
    if status:
        qy = qy.where(WorkflowRun.status == status)
    if workflow:
        qy = qy.where(WorkflowRun.workflow == workflow)
    res = await paginate(db, qy.order_by(WorkflowRun.created_at.desc()), page, size)
    res["by_status"] = dict((await db.execute(select(WorkflowRun.status, func.count()).group_by(WorkflowRun.status))).all())
    return res


@router.post("/workflows/{wid}/retry")
async def retry(wid: uuid.UUID, p: Principal = Admin, db: AsyncSession = Depends(get_db)):
    w = await db.get(WorkflowRun, wid)
    if not w or w.status not in ("failed", "cancelled"):
        raise HTTPException(400, "Only failed/cancelled workflows can be retried")
    w.status, w.attempts, w.next_attempt_at, w.error = "queued", 0, datetime.now(UTC), None
    await audit(db, "admin.workflow_retry", actor_user_id=p.id, target_type="workflow", target_id=wid)
    return row(w)


@router.post("/workflows/{wid}/cancel")
async def cancel(wid: uuid.UUID, p: Principal = Admin, db: AsyncSession = Depends(get_db)):
    w = await db.get(WorkflowRun, wid)
    if not w or w.status in ("completed", "cancelled"):
        raise HTTPException(400, "Workflow cannot be cancelled")
    w.status, w.finished_at = "cancelled", datetime.now(UTC)
    await audit(db, "admin.workflow_cancel", actor_user_id=p.id, target_type="workflow", target_id=wid)
    return row(w)


# ------------------------------------------------------------------ job sources
@router.get("/sources")
async def sources(p: Principal = Admin, db: AsyncSession = Depends(get_db)):
    counts = dict((await db.execute(select(Job.source_id, func.count()).where(Job.is_active.is_(True)).group_by(Job.source_id))).all())
    return [{**row(s), "active_jobs": counts.get(s.id, 0)} for s in (await db.execute(select(JobSource).order_by(JobSource.kind, JobSource.display_name))).scalars()]


class SourceIn(BaseModel):
    kind: Literal["greenhouse", "lever", "remotive", "arbeitnow", "linkedin"]
    identifier: str = Field(pattern=r"^[A-Za-z0-9_\-]{2,100}$")
    display_name: str = Field(min_length=1, max_length=200)
    enabled: bool = True
    min_interval_minutes: int = Field(default=60, ge=15)


@router.post("/sources")
async def add_source(body: SourceIn, p: Principal = Admin, db: AsyncSession = Depends(get_db)):
    if (await db.execute(select(JobSource).where(JobSource.kind == body.kind, JobSource.identifier == body.identifier))).scalar_one_or_none():
        raise HTTPException(409, "Source already exists")
    if body.kind in ("greenhouse", "lever"):
        try:
            found = await FETCHERS[body.kind](body.identifier)
        except Exception as e:
            raise HTTPException(400, f"Could not verify board: {e}")
        if not found:
            raise HTTPException(400, "Board exists but has no open jobs; verify the identifier")
    s = JobSource(**body.model_dump(), license_note=LICENSE_NOTES[body.kind], config={}, last_stats={})
    db.add(s)
    await db.flush()
    await audit(db, "admin.source_added", actor_user_id=p.id, target_type="job_source", target_id=s.id, kind=body.kind)
    return row(s)


class SourcePatch(BaseModel):
    enabled: bool | None = None
    min_interval_minutes: int | None = Field(default=None, ge=15)
    display_name: str | None = None


@router.patch("/sources/{sid}")
async def patch_source(sid: uuid.UUID, body: SourcePatch, p: Principal = Admin, db: AsyncSession = Depends(get_db)):
    s = await db.get(JobSource, sid)
    if not s:
        raise HTTPException(404, "Source not found")
    for k, v in body.model_dump(exclude_unset=True).items():
        setattr(s, k, v)
    await audit(db, "admin.source_updated", actor_user_id=p.id, target_type="job_source", target_id=sid, **body.model_dump(exclude_unset=True))
    return row(s)


@router.post("/sources/{sid}/sync")
async def sync_source(sid: uuid.UUID, p: Principal = Admin, db: AsyncSession = Depends(get_db)):
    s = await db.get(JobSource, sid)
    if not s:
        raise HTTPException(404, "Source not found")
    rid = await orchestrator.enqueue(db, "job_sync", {"source_id": s.id, "force": True}, user_id=p.id,
                                     idempotency_key=f"manualsync:{s.id}:{int(datetime.now(UTC).timestamp() // 60)}")
    return {"queued": bool(rid), "workflow_run_id": str(rid) if rid else None}


# ------------------------------------------------------------------ notifications
class BroadcastIn(BaseModel):
    title: str = Field(max_length=300)
    body: str = Field(max_length=5000)
    role: Literal["student", "agency_admin", "recruiter", "employer"] | None = None
    priority: Literal["low", "normal", "high"] = "normal"


@router.post("/broadcast")
async def broadcast(body: BroadcastIn, p: Principal = Admin, db: AsyncSession = Depends(get_db)):
    q = select(User.id).where(User.is_active.is_(True), User.deleted_at.is_(None))
    if body.role:
        q = q.where(User.role == body.role)
    ids = (await db.execute(q)).scalars().all()
    key = uuid.uuid4().hex[:8]
    for uid in ids:
        await notify(db, uid, "system", body.title, body.body, priority=body.priority, dedupe_key=f"bc:{key}:{uid}")
    await audit(db, "admin.broadcast", actor_user_id=p.id, recipients=len(ids), title=body.title)
    return {"sent": len(ids)}


@router.get("/notifications/stats")
async def notif_stats(p: Principal = Admin, db: AsyncSession = Depends(get_db)):
    since = datetime.now(UTC) - timedelta(days=7)
    rs = (await db.execute(select(Notification.kind, func.count(), func.count().filter(Notification.read_at.is_not(None)),
                                  func.count().filter(Notification.emailed_at.is_not(None)))
                           .where(Notification.created_at >= since).group_by(Notification.kind))).all()
    return [{"kind": k, "sent": n, "read": r, "emailed": e, "read_rate": round(100 * r / n, 1) if n else 0} for k, n, r, e in rs]


# ------------------------------------------------------------------ billing admin
class PlanIn(BaseModel):
    code: str = Field(pattern=r"^[a-z0-9_]{2,60}$")
    name: str
    audience: Literal["student", "agency", "employer", "enterprise"]
    price_minor: int = Field(ge=0)
    currency: str = "INR"
    interval: Literal["month", "year"] = "month"
    ai_credits: int = Field(ge=0)
    limits: dict = {}
    features: list[str] = []
    is_active: bool = True
    sort_order: int = 0


@router.get("/plans")
async def list_plans(p: Principal = Admin, db: AsyncSession = Depends(get_db)):
    plans = (await db.execute(select(SubscriptionPlan).order_by(SubscriptionPlan.sort_order))).scalars().all()
    subs = dict((await db.execute(select(Subscription.plan_id, func.count()).where(Subscription.status == "active").group_by(Subscription.plan_id))).all())
    return [{**row(pl), "active_subscriptions": subs.get(pl.id, 0)} for pl in plans]


@router.put("/plans")
async def upsert_plan(body: PlanIn, p: Principal = Admin, db: AsyncSession = Depends(get_db)):
    pl = (await db.execute(select(SubscriptionPlan).where(SubscriptionPlan.code == body.code))).scalar_one_or_none()
    if pl is None:
        pl = SubscriptionPlan(**body.model_dump())
        db.add(pl)
    else:
        for k, v in body.model_dump().items():
            setattr(pl, k, v)
    await db.flush()
    await audit(db, "admin.plan_upsert", actor_user_id=p.id, target_type="plan", target_id=pl.id, code=body.code, price=body.price_minor)
    return row(pl)


@router.get("/subscriptions")
async def subscriptions(page: int = 1, size: int = 50, p: Principal = Admin, db: AsyncSession = Depends(get_db)):
    q = select(Subscription).order_by(Subscription.created_at.desc())
    res = await paginate(db, q, page, size)
    for s in res["items"]:
        org = await db.get(Organization, uuid.UUID(s["org_id"]))
        pl = await db.get(SubscriptionPlan, uuid.UUID(s["plan_id"]))
        s["org_name"], s["plan_name"], s["org_kind"] = org.name if org else None, pl.name if pl else None, org.kind if org else None
    return res


@router.get("/payments")
async def payments_list(page: int = 1, size: int = 50, p: Principal = Admin, db: AsyncSession = Depends(get_db)):
    return await paginate(db, select(Payment).order_by(Payment.created_at.desc()), page, size, mapper=lambda x: row(x, exclude={"raw"}))


@router.get("/revenue")
async def revenue(p: Principal = Admin, db: AsyncSession = Depends(get_db)):
    monthly = (await db.execute(select(func.date_trunc("month", Payment.created_at).label("m"), func.sum(Payment.amount_minor), func.count())
                                .where(Payment.status == "paid").group_by("m").order_by("m"))).all()
    by_plan = (await db.execute(select(SubscriptionPlan.name, func.count(), func.sum(SubscriptionPlan.price_minor))
                                .join(Subscription, Subscription.plan_id == SubscriptionPlan.id).where(Subscription.status == "active")
                                .group_by(SubscriptionPlan.name))).all()
    mrr = sum(int(x[2] or 0) for x in by_plan)
    return {"monthly": [{"month": m.date().isoformat(), "amount_minor": int(a or 0), "payments": n} for m, a, n in monthly],
            "by_plan": [{"plan": n, "subscriptions": c, "mrr_minor": int(s or 0)} for n, c, s in by_plan], "mrr_minor": mrr}


@router.get("/usage")
async def usage(days: int = 30, p: Principal = Admin, db: AsyncSession = Depends(get_db)):
    since = datetime.now(UTC) - timedelta(days=days)
    by_kind = (await db.execute(select(APIUsage.kind, func.sum(APIUsage.units), func.sum(APIUsage.input_tokens), func.sum(APIUsage.output_tokens),
                                       func.sum(APIUsage.credits)).where(APIUsage.at >= since).group_by(APIUsage.kind))).all()
    by_day = (await db.execute(select(func.date_trunc("day", APIUsage.at).label("d"), func.sum(APIUsage.units),
                                      func.sum(case((APIUsage.kind == "llm", APIUsage.input_tokens + APIUsage.output_tokens), else_=0)))
                               .where(APIUsage.at >= since).group_by("d").order_by("d"))).all()
    top_orgs = (await db.execute(select(Organization.name, func.sum(APIUsage.units)).join(Organization, Organization.id == APIUsage.org_id)
                                 .where(APIUsage.at >= since).group_by(Organization.name).order_by(func.sum(APIUsage.units).desc()).limit(10))).all()
    return {"by_kind": [{"kind": k, "units": int(u or 0), "input_tokens": int(i or 0), "output_tokens": int(o or 0), "credits": int(c or 0)}
                        for k, u, i, o, c in by_kind],
            "by_day": [{"date": d.date().isoformat(), "units": int(u or 0), "llm_tokens": int(t or 0)} for d, u, t in by_day],
            "top_orgs": [{"org": n, "units": int(u or 0)} for n, u in top_orgs]}


@router.get("/audit")
async def audit_logs(action: str | None = None, page: int = 1, size: int = 50, p: Principal = Admin, db: AsyncSession = Depends(get_db)):
    qy = select(AuditLog)
    if action:
        qy = qy.where(AuditLog.action.ilike(f"%{action}%"))
    return await paginate(db, qy.order_by(AuditLog.at.desc()), page, size)


# ------------------------------------------------------------------ interview report moderation
@router.get("/interview-reports")
async def flagged_reports(status: Literal["flagged", "hidden", "published"] = "flagged", p: Principal = Admin,
                          db: AsyncSession = Depends(get_db)):
    from app.models import InterviewReport

    rs = (await db.execute(select(InterviewReport).where(InterviewReport.status == status)
                           .order_by(InterviewReport.created_at.desc()).limit(200))).scalars().all()
    return [row(r, exclude={"student_id"}) for r in rs]


class ReportModeration(BaseModel):
    action: Literal["publish", "remove"]


@router.post("/interview-reports/{rid}")
async def moderate_report(rid: uuid.UUID, body: ReportModeration, p: Principal = Admin, db: AsyncSession = Depends(get_db)):
    from app.models import InterviewReport

    r = await db.get(InterviewReport, rid)
    if not r:
        raise HTTPException(404, "Report not found")
    r.status = "published" if body.action == "publish" else "hidden"
    await audit(db, f"interview_report.{body.action}", actor_user_id=p.id, target_type="interview_report", target_id=rid)
    return {"ok": True, "status": r.status}
