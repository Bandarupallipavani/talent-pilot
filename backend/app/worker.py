"""Background worker: executes queued workflows, runs the scheduler, sends reminders/digests.
Run with:  python -m app.worker   (scale horizontally; claiming is lock-safe)."""
import asyncio
import contextlib
import logging
import signal
from datetime import UTC, datetime, timedelta

from sqlalchemy import select

from app.agents import orchestrator
from app.core.config import settings
from app.core.db import SessionLocal
from app.core.redis import get_redis
from app.models import Interview, Notification, Student, User
from app.services.events import notify
from app.core.observability import init_sentry

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
log = logging.getLogger("talentpilot.worker")
_stop = asyncio.Event()


async def scheduler_loop():
    while not _stop.is_set():
        try:
            async with SessionLocal() as db:
                r = await orchestrator.schedule_due(db)
                if r["sources"] or r["monitors"]:
                    log.info("scheduled %s", r)
            await housekeeping()
            await get_redis().set("worker:heartbeat", datetime.now(UTC).isoformat(), ex=300)
        except Exception:
            log.exception("scheduler tick failed")
        try:
            await asyncio.wait_for(_stop.wait(), timeout=60)
        except TimeoutError:
            pass


async def housekeeping():
    now = datetime.now(UTC)
    async with SessionLocal() as db:
        # Interview reminders 24h ahead
        rows = (await db.execute(select(Interview).where(Interview.status == "scheduled", Interview.reminder_sent_at.is_(None),
                                                         Interview.scheduled_at > now, Interview.scheduled_at <= now + timedelta(hours=24)))).scalars().all()
        for iv in rows:
            st = await db.get(Student, iv.student_id)
            await notify(db, st.user_id, "interview", f"Interview reminder: {iv.title}",
                         f"Scheduled for {iv.scheduled_at:%a %d %b %Y, %H:%M} UTC ({iv.mode})" + (f" — {iv.location}" if iv.location else ""),
                         data={"interview_id": str(iv.id), "link": "/student/applications"}, priority="high",
                         dedupe_key=f"ivrem:{iv.id}")
            iv.reminder_sent_at = now
        # Referral requests with no update after 7 days get one follow-up suggestion (Referral agent).
        from app.agents.referral import due_follow_ups

        await due_follow_ups(db)
        # Deadline radar: 3-day and 1-day reminders every 15 minutes, and a Monday-morning summary (India time).
        # Redis keys keep several workers from doing the same scan; notification dedupe keys make each one send once.
        from app.services import radar

        try:
            async with db.begin_nested():  # a failure here must not lose the reminders above
                if await get_redis().set(f"radar:scan:{now:%Y%m%d%H}:{now.minute // 15}", "1", nx=True, ex=1800):
                    await radar.send_reminders(db, now)
                local = now.astimezone(radar.TZ)
                year, week, weekday = local.isocalendar()
                if weekday == 1 and local.hour >= 8 and await get_redis().set(f"radar:weekly:{year}-{week}", "1", nx=True, ex=8 * 86400):
                    await radar.send_weekly_digest(db, now)
                # Invite students to share interviews that just happened (feeds the company playbooks).
                if await get_redis().set(f"playbook:ask:{now:%Y%m%d%H}", "1", nx=True, ex=7200):
                    from app.services import playbook

                    await playbook.ask_for_reports(db, now)
        except Exception:
            log.exception("deadline radar reminders failed")
        # Email copies of recent high-priority notifications (agent decides per user preference)
        recent = (await db.execute(select(Notification.id).where(Notification.created_at >= now - timedelta(minutes=30),
                                                                 Notification.emailed_at.is_(None),
                                                                 Notification.priority == "high"))).scalars().all()
        for nid in recent:
            await orchestrator.enqueue(db, "student_email", {"notification_id": nid}, idempotency_key=f"nemail:{nid}", max_attempts=2)
        # Daily digests (users who enabled them; hour in UTC)
        users = (await db.execute(select(User).where(User.role == "student", User.is_active.is_(True)))).scalars().all()
        for u in users:
            prefs = u.notification_prefs or {}
            if prefs.get("daily_digest") and now.hour == int(prefs.get("digest_hour_utc", 3)):
                from app.agents.base import RunContext
                from app.agents.monitoring import daily_digest

                key = f"digest:{u.id}:{now.date()}"
                if await get_redis().set(key, "1", nx=True, ex=86400):
                    await daily_digest(RunContext(db=db, user_id=u.id), user_id=u.id)
        await db.commit()


_wake = asyncio.Event()


_wake_gen = 0  # bumped on every wake-up, so a lane that was busy in claim() when one arrived does not sleep through it


async def _idle(seen_gen: int | None = None) -> None:
    """Wait until new work is announced, the worker stops, or the poll interval passes (the fallback).
    `seen_gen` is the wake generation read before the lane's last claim(); if a wake-up came since, return at once."""
    if seen_gen is not None and seen_gen != _wake_gen:
        return
    waits = [asyncio.ensure_future(_stop.wait()), asyncio.ensure_future(_wake.wait())]
    try:
        await asyncio.wait(waits, timeout=settings.worker_poll_seconds, return_when=asyncio.FIRST_COMPLETED)
    finally:
        for w in waits:
            w.cancel()


async def wake_listener():
    """Redis pub/sub: enqueue() announces new runs after commit, so idle lanes claim them right away."""
    global _wake_gen
    while not _stop.is_set():
        pubsub = None
        try:
            pubsub = get_redis().pubsub()
            await pubsub.subscribe(orchestrator.WAKE_CHANNEL)
            while not _stop.is_set():
                msg = await pubsub.get_message(ignore_subscribe_messages=True, timeout=5.0)
                if msg:
                    _wake_gen += 1
                    _wake.set()
                    await asyncio.sleep(0)  # let every idle lane see it
                    _wake.clear()
        except Exception:
            log.warning("wake listener lost its Redis connection; relying on polling for 5s")
            # Wait out the outage, but exit at once if the worker is shutting down.
            with contextlib.suppress(TimeoutError):
                await asyncio.wait_for(_stop.wait(), 5)
        finally:
            if pubsub is not None:  # release the connection before reconnecting, or a flapping Redis leaks one per retry
                with contextlib.suppress(Exception):
                    await pubsub.aclose()


async def worker_loop(n: int):
    while not _stop.is_set():
        try:
            gen = _wake_gen
            async with SessionLocal() as db:
                # Lane 0 is reserved for interactive workflows so users never wait behind batch syncs.
                run = await orchestrator.claim(db, interactive_only=(n == 0))
            if run is None:
                await _idle(gen)
                continue
            status = await orchestrator.execute(run.id)
            log.info("[%d] workflow %s %s -> %s", n, run.workflow, run.id, status)
        except Exception:
            log.exception("worker loop error")
            await asyncio.sleep(2)


async def main(concurrency: int = 3):
    loop = asyncio.get_running_loop()
    for sig in (signal.SIGINT, signal.SIGTERM):
        try:
            loop.add_signal_handler(sig, _stop.set)
        except NotImplementedError:  # Windows event loops have no add_signal_handler
            signal.signal(sig, lambda *_: loop.call_soon_threadsafe(_stop.set))
    init_sentry("worker")
    log.info("worker %s starting (concurrency=%d)", orchestrator.WORKER_ID, concurrency)
    await asyncio.gather(scheduler_loop(), wake_listener(), *[worker_loop(i) for i in range(concurrency)])


if __name__ == "__main__":
    asyncio.run(main())
