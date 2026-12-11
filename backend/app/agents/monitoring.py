"""Agent 6 — Continuous Job Monitoring; Agent 9 — Student Communication."""
from datetime import UTC, datetime, timedelta

from sqlalchemy import and_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.agents.ats_apply import _primary_resume, jd_dict
from app.agents.base import AgentSpec, RunContext, action, register
from app.agents.jobs import _pref_filters, match_student
from app.agents.profile_io import get_profile, profile_to_dict
from app.models import Job, JobMatch, JobMonitor, Notification, Student, User
from app.services import ats, mailer
from app.services.events import notify
from app.services.matching import RECOMMENDATION_TEXT

MONITOR = register(AgentSpec(
    key="job_monitoring", name="Continuous Job Monitoring Agent",
    description="Runs on each student's schedule (default every 60 minutes), finds newly discovered jobs that fit "
                "their preferences, scores them and raises real-time alerts for strong matches.",
    tools=["scheduler", "preference_filters", "explainable_matcher", "ats_estimator", "realtime_notifications"],
    permissions=["jobs:read", "matches:write", "notifications:write"],
))
STUDENT_COMM = register(AgentSpec(
    key="student_communication", name="Student Communication Agent",
    description="Sends personalized in-app, browser and email notifications to students about jobs, approvals, "
                "applications, interviews, HR responses and outcomes, honoring each student's preferences.",
    tools=["in_app_notifications", "websocket_push", "smtp_email", "daily_digest"],
    permissions=["notifications:write", "email:send_to_student"],
))


@action("job_monitoring", "run_monitor")
async def run_monitor(ctx: RunContext, student_id) -> dict:
    db = ctx.db
    mon = (await db.execute(select(JobMonitor).where(JobMonitor.student_id == student_id))).scalar_one_or_none()
    student = await db.get(Student, student_id)
    now = datetime.now(UTC)
    if mon is None or not mon.enabled:
        return {"skipped": "disabled"}
    since = mon.last_run_at or (now - timedelta(days=7))
    conds = _pref_filters(student.preferences or {}) + [Job.first_seen_at >= since - timedelta(minutes=5)]
    new_ids = (await db.execute(select(Job.id).where(and_(*conds)).limit(1000))).scalars().all()
    alerts = 0
    if new_ids:
        await match_student(RunContext(db=db, org_id=ctx.org_id, user_id=ctx.user_id), student_id=student_id, job_ids=list(new_ids))
        prof = await get_profile(db, student_id)
        pd = profile_to_dict(prof)
        resume = await _primary_resume(db, student_id)
        matches = (await db.execute(select(JobMatch).where(
            JobMatch.student_id == student_id, JobMatch.job_id.in_(new_ids), JobMatch.eligible.is_(True),
            JobMatch.overall >= mon.min_match_score, JobMatch.notified_at.is_(None)).order_by(JobMatch.overall.desc()).limit(10))).scalars().all()
        for m in matches:
            j = m.job
            est = ats.score(resume.parsed_text or "", pd, jd_dict(j), sections_found=(resume.sections or {}).get("found"),
                            mime=resume.mime_type)["overall"] if resume else None
            body = (f"{j.company_name} · {j.location or 'Location n/a'} · {(j.experience_level or 'any level').title()}\n"
                    f"Job match: {m.overall:.0f}%" + (f" · Estimated ATS compatibility: {est:.0f}%" if est is not None else "")
                    + f"\n{RECOMMENDATION_TEXT[m.recommendation]}")
            n = await notify(db, student.user_id, "new_job", f"New job opportunity: {j.title}", body,
                             data={"job_id": str(j.id), "match": m.overall, "ats_estimate": est, "company": j.company_name,
                                   "location": j.location, "experience_level": j.experience_level,
                                   "recommendation": m.recommendation, "url": j.url, "link": f"/student/jobs/{j.id}"},
                             priority="high" if m.overall >= 80 else "normal", dedupe_key=f"newjob:{student_id}:{j.id}")
            m.notified_at = now
            m.status = "notified"
            if n:
                alerts += 1
    mon.last_run_at = now
    mon.next_run_at = now + timedelta(minutes=max(15, mon.frequency_minutes))
    mon.last_result = {"new_jobs_considered": len(new_ids), "alerts": alerts, "at": now.isoformat()}
    await db.flush()
    return mon.last_result


@action("student_communication", "email_notification")
async def email_notification(ctx: RunContext, notification_id) -> dict:
    """Email a copy of a notification if the student enabled email for that kind and SMTP is configured."""
    db: AsyncSession = ctx.db
    n = await db.get(Notification, notification_id)
    user = await db.get(User, n.user_id)
    prefs = user.notification_prefs or {}
    if not prefs.get("email", {}).get(n.kind, n.priority == "high"):
        return {"status": "skipped_by_preference"}
    if n.emailed_at:
        return {"status": "already_sent"}
    body = f"Hi {user.full_name.split()[0]},\n\n{n.body}\n\nOpen TalentPilot: {n.data.get('link', '/')}\n\n— TalentPilot AI\n" \
           f"(Change email preferences in Account Settings.)"
    res = await mailer.send([user.email], n.title, body)
    if res.status == "sent":
        n.emailed_at = datetime.now(UTC)
    return {"status": res.status, "error": res.error}


@action("student_communication", "daily_digest")
async def daily_digest(ctx: RunContext, user_id) -> dict:
    db = ctx.db
    user = await db.get(User, user_id)
    since = datetime.now(UTC) - timedelta(days=1)
    items = (await db.execute(select(Notification).where(Notification.user_id == user_id, Notification.created_at >= since)
                              .order_by(Notification.created_at.desc()))).scalars().all()
    if not items:
        return {"status": "nothing_to_send"}
    jobs = [i for i in items if i.kind == "new_job"]
    body = f"Your TalentPilot summary for the last 24 hours ({len(items)} updates):\n\n"
    if jobs:
        body += "New matching jobs:\n" + "\n".join(f"  • {i.title.replace('New job opportunity: ', '')} — "
                                                     f"{i.data.get('company')} ({i.data.get('match', 0):.0f}% match)" for i in jobs[:10]) + "\n\n"
    others = [i for i in items if i.kind != "new_job"]
    if others:
        body += "Other updates:\n" + "\n".join(f"  • {i.title}" for i in others[:10])
    await notify(db, user_id, "system", "Daily summary", body, dedupe_key=f"digest:{user_id}:{datetime.now(UTC).date()}")
    res = await mailer.send([user.email], "Your TalentPilot daily summary", body) if (user.notification_prefs or {}).get("daily_digest_email") else None
    return {"status": "ok", "items": len(items), "email": res.status if res else "not_requested"}
