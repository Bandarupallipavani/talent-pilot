"""Agent Orchestrator: persistent, resumable multi-agent workflows.

* Every workflow run is a row in `workflow_runs` with its step list, current step and accumulated context.
* The worker claims runs with SELECT ... FOR UPDATE SKIP LOCKED (safe with many workers).
* A step may pause the run for human approval (status=waiting_approval); approving re-queues it at that step.
* Failures retry with exponential backoff up to max_attempts; completed steps are never re-run.
* Idempotency keys prevent duplicate runs for the same subject (e.g. the same resume upload).
"""
import asyncio
import logging
import socket
import uuid
from collections.abc import Awaitable, Callable
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta

from sqlalchemy import or_, select, update
from sqlalchemy.dialects.postgresql import insert as pg_insert
from sqlalchemy.ext.asyncio import AsyncSession

from app.agents import ats_apply, career, email_intel, jobs, learning, monitoring, recruiting, referral, resume_intel  # noqa: F401 (registers agents)
from app.agents.base import RunContext
from app.core.db import SessionLocal
from app.models import Application, EmailDraft, Job, JobMonitor, JobSource, Student, WorkflowRun
from app.services.events import notify

log = logging.getLogger("talentpilot.orchestrator")
WORKER_ID = f"{socket.gethostname()}:{uuid.uuid4().hex[:6]}"


class NeedsApproval(Exception):
    def __init__(self, request: dict):
        self.request = request


StepFn = Callable[[RunContext, dict], Awaitable[dict | None]]


@dataclass
class Step:
    name: str
    agent: str
    fn: StepFn


# ------------------------------------------------------------------ step implementations
async def s_process_resume(ctx: RunContext, c: dict):
    return await resume_intel.process_resume(ctx, resume_id=uuid.UUID(c["resume_id"]))


async def s_match_student(ctx: RunContext, c: dict):
    if c.get("status") in ("rejected", "failed"):
        return {"skipped": "resume not parsed"}
    return await jobs.match_student(ctx, student_id=uuid.UUID(c["student_id"]))


async def s_ensure_monitor(ctx: RunContext, c: dict):
    sid = uuid.UUID(c["student_id"])
    mon = (await ctx.db.execute(select(JobMonitor).where(JobMonitor.student_id == sid))).scalar_one_or_none()
    if mon is None:
        ctx.db.add(JobMonitor(student_id=sid, frequency_minutes=60, next_run_at=datetime.now(UTC)))
    return {"monitor": "ok"}


async def s_sync_source(ctx: RunContext, c: dict):
    return await jobs.sync_source(ctx, source_id=uuid.UUID(c["source_id"]), force=bool(c.get("force")))


async def s_analyze_new(ctx: RunContext, c: dict):
    ids = [uuid.UUID(x) for x in c.get("new_ids", [])] or await jobs.jobs_needing_analysis(ctx.db)
    total = 0
    for i in range(0, len(ids), 200):
        r = await jobs.analyze_jobs(ctx, job_ids=ids[i:i + 200])
        total += r["analyzed"]
        await ctx.db.commit()
    return {"analyzed": total, "new_ids": []}


async def s_reanalyze(ctx: RunContext, c: dict):
    """Re-analyze postings left behind by an analyzer upgrade, in bounded batches."""
    total = 0
    for _ in range(50):  # at most 10k jobs per run; the scheduler re-enqueues if more remain
        ids = await jobs.jobs_needing_analysis(ctx.db, limit=200)
        if not ids:
            break
        r = await jobs.analyze_jobs(ctx, job_ids=ids)
        total += r["analyzed"]
        await ctx.db.commit()
    return {"reanalyzed": total}


async def s_rematch_all(ctx: RunContext, c: dict):
    """Queue a rematch for every student with a profile so stored scores reflect the current engine."""
    from app.models import CandidateProfile

    sids = (await ctx.db.execute(select(CandidateProfile.student_id))).scalars().all()
    queued = 0
    for sid in sids:
        # Background lane: a system-wide rematch must never queue ahead of a student who is waiting on their own.
        if await enqueue(ctx.db, "job_rematch", {"student_id": sid}, idempotency_key=f"rematch-all:{c.get('tag')}:{sid}",
                         priority=BACKGROUND_PRIORITY):
            queued += 1
    return {"rematches_queued": queued}


async def s_prepare_application(ctx: RunContext, c: dict):
    return await ats_apply.prepare(ctx, student_id=uuid.UUID(c["student_id"]), job_id=uuid.UUID(c["job_id"]))


async def s_await_student_approval(ctx: RunContext, c: dict):
    app = await ctx.db.get(Application, uuid.UUID(c["application_id"]))
    if app.approval_status == "approved":
        return {"approved_at": app.approved_at.isoformat() if app.approved_at else None}
    if app.approval_status == "declined":
        return {"declined": True}
    raise NeedsApproval({"kind": "application_submission", "application_id": str(app.id),
                         "message": "Student must review and approve the application before submission."})


async def s_submission_handoff(ctx: RunContext, c: dict):
    if c.get("declined"):
        return {"submission": "declined_by_student"}
    app = await ctx.db.get(Application, uuid.UUID(c["application_id"]))
    job = await ctx.db.get(Job, app.job_id)
    st = await ctx.db.get(Student, app.student_id)
    await ats_apply.set_status(ctx.db, app, "prepared", agent="application",
                               note=("Approved. Open the employer's form with the TalentPilot extension to fill it, then submit it yourself."
                                     if (app.form_schema or {}).get("ats") else
                                     "Approved. Guided manual submission: open the employer's page and submit."))
    await notify(ctx.db, st.user_id, "application", f"Ready to submit: {job.title}",
                 f"Open {job.company_name}'s application page, upload your tailored resume, then click "
                 f"'I've submitted' and enter the confirmation reference you receive.",
                 data={"application_id": str(app.id), "apply_url": job.apply_url or job.url, "link": f"/student/applications/{app.id}"},
                 priority="high", dedupe_key=f"handoff:{app.id}")
    return {"submission": "guided_manual", "apply_url": job.apply_url or job.url}


async def s_monitor(ctx: RunContext, c: dict):
    return await monitoring.run_monitor(ctx, student_id=uuid.UUID(c["student_id"]))


async def s_career(ctx: RunContext, c: dict):
    return await career.career_report(ctx, student_id=uuid.UUID(c["student_id"]))


async def s_match_requirement(ctx: RunContext, c: dict):
    return await recruiting.match_requirement(ctx, requirement_id=uuid.UUID(c["requirement_id"]),
                                              agency_org_id=uuid.UUID(c["agency_org_id"]))


async def s_email_sync(ctx: RunContext, c: dict):
    return await email_intel.sync_account(ctx, account_id=uuid.UUID(c["account_id"]), days=int(c.get("days", 14)))


async def s_email_notification(ctx: RunContext, c: dict):
    return await monitoring.email_notification(ctx, notification_id=uuid.UUID(c["notification_id"]))


async def s_send_draft(ctx: RunContext, c: dict):
    from app.services.outbox import send_draft

    d = await ctx.db.get(EmailDraft, uuid.UUID(c["draft_id"]))
    return await send_draft(ctx.db, d)


async def s_github_analysis(ctx: RunContext, c: dict):
    return await learning.analyze_github(ctx, student_id=uuid.UUID(c["student_id"]))


WORKFLOWS: dict[str, list[Step]] = {
    "student_onboarding": [Step("process_resume", "resume_intelligence", s_process_resume),
                           Step("match_jobs", "jd_intelligence", s_match_student),
                           Step("ensure_monitor", "job_monitoring", s_ensure_monitor)],
    "student_application": [Step("prepare_application", "application", s_prepare_application),
                            Step("student_approval", "application", s_await_student_approval),
                            Step("submission_handoff", "application", s_submission_handoff)],
    "job_sync": [Step("sync_source", "job_discovery", s_sync_source),
                 Step("analyze_jobs", "jd_intelligence", s_analyze_new)],
    "job_rematch": [Step("match_jobs", "jd_intelligence", s_match_student)],
    "job_reanalyze": [Step("reanalyze", "jd_intelligence", s_reanalyze),
                      Step("rematch_all", "jd_intelligence", s_rematch_all)],
    "job_monitor": [Step("monitor", "job_monitoring", s_monitor)],
    "career_report": [Step("career_report", "career_intelligence", s_career)],
    "agency_requirement": [Step("match_candidates", "candidate_matching", s_match_requirement)],
    "email_sync": [Step("sync", "email_intelligence", s_email_sync)],
    "student_email": [Step("send", "student_communication", s_email_notification)],
    "send_email": [Step("send", "hr_communication", s_send_draft)],
    "github_analysis": [Step("analyze_github", "learning", s_github_analysis)],
}


# ------------------------------------------------------------------ queue API
# Workflows a person is actively waiting on are claimed before background batch work, and worker lane 0 only
# takes these, so a long job-board sync can never starve a resume upload or an approval.
INTERACTIVE = {"student_onboarding", "student_application", "job_rematch", "career_report", "agency_requirement",
               "send_email", "student_email", "github_analysis"}
BACKGROUND_PRIORITY = 5


def priority_of(workflow: str) -> int:
    return 0 if workflow in INTERACTIVE else BACKGROUND_PRIORITY


async def enqueue(db: AsyncSession, workflow: str, context: dict, *, org_id=None, user_id=None, subject_type: str | None = None,
                  subject_id=None, idempotency_key: str | None = None, max_attempts: int = 3,
                  priority: int | None = None) -> uuid.UUID | None:
    """`priority` overrides the workflow's default, e.g. a system-wide rematch runs in the background lane even
    though a rematch a student asked for is interactive."""
    if workflow not in WORKFLOWS:
        raise ValueError(f"unknown workflow {workflow}")
    steps = [{"name": s.name, "agent": s.agent, "status": "pending"} for s in WORKFLOWS[workflow]]
    now = datetime.now(UTC)
    stmt = pg_insert(WorkflowRun).values(
        id=uuid.uuid4(), workflow=workflow, org_id=org_id, user_id=user_id, subject_type=subject_type,
        subject_id=str(subject_id) if subject_id else None, idempotency_key=idempotency_key, status="queued",
        current_step=0, steps=steps, context={k: (str(v) if isinstance(v, uuid.UUID) else v) for k, v in context.items()},
        attempts=0, max_attempts=max_attempts, next_attempt_at=now, created_at=now, updated_at=now, approval_request={},
        priority=priority_of(workflow) if priority is None else priority)
    if idempotency_key:
        stmt = stmt.on_conflict_do_nothing(index_elements=["idempotency_key"])
    rid = (await db.execute(stmt.returning(WorkflowRun.id))).scalar_one_or_none()
    if rid:
        _wake_after_commit(db)
    return rid


def _wake_after_commit(db: AsyncSession) -> None:
    """Tell idle workers to look at the queue as soon as this transaction commits, instead of on their next poll."""
    from sqlalchemy import event

    sync = db.sync_session
    sync.info["_wf_wake"] = True
    if not sync.info.get("_wf_hooks"):  # hooks are registered once per session and act only when a wake is pending
        sync.info["_wf_hooks"] = True
        event.listen(sync, "after_commit", _hook_commit)
        event.listen(sync, "after_soft_rollback", _hook_rollback)


def _hook_commit(session) -> None:
    if not session.info.pop("_wf_wake", None):
        return
    try:
        t = asyncio.get_running_loop().create_task(_publish_wake())
    except RuntimeError:  # no event loop (sync use): workers will pick it up on their next poll
        return
    _pending.add(t)
    t.add_done_callback(_pending.discard)


def _hook_rollback(session, previous_transaction) -> None:
    # Only the outermost rollback discards the queued runs. A failed savepoint (begin_nested) inside a transaction
    # that later commits must not cancel the wake-up.
    if previous_transaction.parent is None:
        session.info.pop("_wf_wake", None)


WAKE_CHANNEL = "workflows:wake"
_pending: set = set()  # keeps wake-up tasks referenced until they finish


async def _publish_wake() -> None:
    try:
        from app.core.redis import get_redis

        await get_redis().publish(WAKE_CHANNEL, "1")
    except Exception:  # best effort: workers still poll
        pass


async def resume_after_approval(db: AsyncSession, run_id: uuid.UUID) -> None:
    await db.execute(update(WorkflowRun).where(WorkflowRun.id == run_id, WorkflowRun.status == "waiting_approval")
                     .values(status="queued", next_attempt_at=datetime.now(UTC), approval_request={}))
    _wake_after_commit(db)


async def claim(db: AsyncSession, interactive_only: bool = False) -> WorkflowRun | None:
    now = datetime.now(UTC)
    stale = now - timedelta(minutes=15)
    q = (select(WorkflowRun).where(or_(
        (WorkflowRun.status == "queued") & (WorkflowRun.next_attempt_at <= now),
        (WorkflowRun.status == "running") & (WorkflowRun.locked_at < stale))))  # crash recovery
    if interactive_only:
        q = q.where(WorkflowRun.priority < BACKGROUND_PRIORITY)
    q = q.order_by(WorkflowRun.priority, WorkflowRun.next_attempt_at).limit(1).with_for_update(skip_locked=True)
    run = (await db.execute(q)).scalar_one_or_none()
    if run:
        run.status, run.locked_by, run.locked_at = "running", WORKER_ID, now
        await db.commit()
    return run


async def execute(run_id: uuid.UUID) -> str:
    async with SessionLocal() as db:
        run = await db.get(WorkflowRun, run_id)
        steps = WORKFLOWS[run.workflow]
        ctx = RunContext(db=db, org_id=run.org_id, user_id=run.user_id, workflow_run_id=run.id)
        context = dict(run.context)
        step_state = [dict(s) for s in run.steps]
        while run.current_step < len(steps):
            st = steps[run.current_step]
            step_state[run.current_step]["status"] = "running"
            step_state[run.current_step]["started_at"] = datetime.now(UTC).isoformat()
            try:
                result = await st.fn(ctx, context) or {}
                await db.commit()
            except NeedsApproval as na:
                await db.rollback()
                run = await db.get(WorkflowRun, run_id)
                step_state[run.current_step]["status"] = "waiting_approval"
                run.steps, run.status, run.approval_request = step_state, "waiting_approval", na.request
                run.locked_by = None
                await db.commit()
                return "waiting_approval"
            except Exception as e:
                await db.rollback()
                run = await db.get(WorkflowRun, run_id)
                run.attempts += 1
                step_state[run.current_step].update(status="failed", error=f"{type(e).__name__}: {e}"[:500])
                run.steps, run.error, run.locked_by = step_state, f"{st.name}: {type(e).__name__}: {e}"[:2000], None
                if run.attempts >= run.max_attempts or isinstance(e, (PermissionError, ValueError)):
                    run.status, run.finished_at = "failed", datetime.now(UTC)
                else:
                    run.status = "queued"
                    run.next_attempt_at = datetime.now(UTC) + timedelta(seconds=30 * 2 ** run.attempts)
                await db.commit()
                log.warning("workflow %s %s step %s failed: %s", run.workflow, run.id, st.name, e)
                return run.status
            run = await db.get(WorkflowRun, run_id)
            context.update({k: v for k, v in result.items() if isinstance(v, (str, int, float, bool, list, dict, type(None)))})
            step_state[run.current_step].update(status="completed", finished_at=datetime.now(UTC).isoformat(),
                                                result={k: v for k, v in result.items() if k != "new_ids"})
            run.current_step += 1
            run.context, run.steps = context, step_state
            await db.commit()
        run.status, run.finished_at, run.locked_by, run.error = "completed", datetime.now(UTC), None, None
        await db.commit()
        return "completed"


# ------------------------------------------------------------------ scheduler
async def schedule_due(db: AsyncSession) -> dict:
    """Enqueue periodic work: source syncs, student monitors. Idempotency keys make this safe to call often."""
    now = datetime.now(UTC)
    n_src = n_mon = 0
    for src in (await db.execute(select(JobSource).where(JobSource.enabled.is_(True)))).scalars():
        if src.last_run_at is None or now - src.last_run_at >= timedelta(minutes=src.min_interval_minutes):
            slot = int(now.timestamp() // (src.min_interval_minutes * 60))
            if await enqueue(db, "job_sync", {"source_id": src.id}, subject_type="job_source", subject_id=src.id,
                             idempotency_key=f"sync:{src.id}:{slot}"):
                n_src += 1
    mons = (await db.execute(select(JobMonitor).where(JobMonitor.enabled.is_(True),
                                                      or_(JobMonitor.next_run_at.is_(None), JobMonitor.next_run_at <= now)))).scalars().all()
    for m in mons:
        st = await db.get(Student, m.student_id)
        if await enqueue(db, "job_monitor", {"student_id": m.student_id}, org_id=st.org_id, user_id=st.user_id,
                         subject_type="student", subject_id=m.student_id,
                         idempotency_key=f"mon:{m.student_id}:{int(now.timestamp() // 600)}"):
            n_mon += 1
        m.next_run_at = now + timedelta(minutes=max(15, m.frequency_minutes))
    # Analyzer upgrades: re-analyze stale postings (and then rematch students) in the background, once per hour slot.
    from app.services.jd_analyzer import ANALYZER_VERSION

    stale = (await db.execute(select(Job.id).where(Job.is_active.is_(True), Job.analyzed_at.is_not(None),
                                                   Job.analyzer_version < ANALYZER_VERSION).limit(1))).first()
    if stale:
        await enqueue(db, "job_reanalyze", {"tag": f"v{ANALYZER_VERSION}"},
                      idempotency_key=f"reanalyze:v{ANALYZER_VERSION}:{int(now.timestamp() // 3600)}")
    await db.commit()
    return {"sources": n_src, "monitors": n_mon}
