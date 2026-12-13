"""Agent performance changes must not change results: skill extraction, matching writes, queue lanes."""
import pytest
from sqlalchemy import select

from app.services import jd_analyzer
from app.services import skills_taxonomy as tax
from tests.conftest import register, run_workflows
from tests.fixtures import JD_TEXT, resume_docx_bytes

DOCX = "application/vnd.openxmlformats-officedocument.wordprocessingml.document"


def _reference_extract(text: str, skill_list_context: bool = False, cands=None) -> dict:
    """The original extractor: every pattern, no pre-filtering."""
    low = text.lower()
    found: dict[str, int] = {}
    for canon, _cat, pat, ambiguous, _needles in tax._compiled():
        if ambiguous and not skill_list_context:
            continue
        hits = len(pat.findall(low))
        if hits:
            found[canon] = max(found.get(canon, 0), hits)
    return found


SAMPLES = [
    JD_TEXT,
    "Senior React Native developer. Must know React, Node.js, TypeScript and CI/CD. Go and R are a plus.",
    "Skills: C++, C#, .NET, ASP.NET Core, machine-learning, Machine  Learning, deep learning, NLP, scikit-learn",
    "Data engineer: Apache Spark, Kafka, Airflow, dbt, Snowflake, AWS S3, GCP BigQuery, SQL, Power BI, Excel",
    "",
]


@pytest.mark.parametrize("text", SAMPLES)
@pytest.mark.parametrize("ctx", [False, True])
def test_filtered_extraction_matches_the_full_scan(text, ctx):
    assert tax.extract_skills(text, ctx) == _reference_extract(text, ctx)
    # Narrowing with candidates from a containing text never changes the answer.
    for line in text.split("\n") or [""]:
        assert tax.extract_skills(line, ctx, cands=tax.candidates(text)) == _reference_extract(line, ctx)


def test_analyzer_output_is_unchanged_by_candidate_narrowing(monkeypatch):
    fast = [jd_analyzer.analyze_job("Backend Engineer (Python)", t) for t in SAMPLES]
    monkeypatch.setattr(tax, "extract_skills", _reference_extract)
    assert fast == [jd_analyzer.analyze_job("Backend Engineer (Python)", t) for t in SAMPLES]


def test_canonical_lookup_matches_a_linear_scan():
    def linear(name):
        n = name.strip().lower()
        for canon, (_, aliases) in tax._T.items():
            if n and (n == canon.lower() or n in (a.lower() for a in aliases)):
                return canon
        return None

    names = list(tax._T) + [a for _, (_, al) in tax._T.items() for a in al] + ["  python  ", "NODE.JS", "nonsense", ""]
    assert all(tax.canonical(n) == linear(n) for n in names)


@pytest.mark.integration
async def test_system_rematch_runs_in_the_background_lane(app_client):
    from app.agents import orchestrator
    from app.core.db import SessionLocal
    from app.models import WorkflowRun

    c = app_client
    s = await register(c)
    await c.post("/student/resumes", headers=s["headers"], files={"file": ("cv.docx", resume_docx_bytes(), DOCX)})
    await run_workflows()
    async with SessionLocal() as db:
        from app.agents.base import RunContext

        await orchestrator.s_rematch_all(RunContext(db=db), {"tag": "perf-test"})
        await db.commit()
        runs = (await db.execute(select(WorkflowRun).where(WorkflowRun.workflow == "job_rematch",
                                                           WorkflowRun.idempotency_key.like("rematch-all:perf-test:%")))).scalars().all()
        assert runs and all(r.priority == orchestrator.BACKGROUND_PRIORITY for r in runs)
    # A rematch the student asks for stays interactive and is claimed first.
    r = await c.post("/student/matches/refresh", headers=s["headers"])
    assert r.json()["queued"]
    async with SessionLocal() as db:
        mine = await db.get(WorkflowRun, r.json()["workflow_run_id"])
        assert mine.priority == 0
        first = await orchestrator.claim(db, interactive_only=True)
        assert first is not None and first.priority == 0
    await run_workflows()


@pytest.mark.integration
async def test_batched_matching_upserts_and_updates(app_client):
    """Matching twice updates the same rows (no duplicates), and the monitor can still read job text afterwards."""
    from app.agents.base import RunContext
    from app.agents.jobs import match_student
    from app.agents.monitoring import run_monitor
    from app.core.db import SessionLocal
    from app.models import JobMatch, JobMonitor, Student

    c = app_client
    emp = await register(c, "employer")
    for title in ("Python Developer", "Backend Engineer", "Data Analyst"):
        await c.post("/employer/jobs", headers=emp["headers"], json={"title": title, "description": JD_TEXT})
    await run_workflows()
    s = await register(c)
    await c.post("/student/resumes", headers=s["headers"], files={"file": ("cv.docx", resume_docx_bytes(), DOCX)})
    await run_workflows()
    async with SessionLocal() as db:
        st = (await db.execute(select(Student).where(Student.user_id == s["user"]["id"]))).scalar_one()
        before = (await db.execute(select(JobMatch).where(JobMatch.student_id == st.id))).scalars().all()
        assert before
        r = await match_student(RunContext(db=db), student_id=st.id)
        await db.commit()
        after = (await db.execute(select(JobMatch).where(JobMatch.student_id == st.id))).scalars().all()
        assert r["matched"] >= len(before) and len({m.job_id for m in after}) == len(after)
        assert all(m.status in ("new", "saved", "dismissed", "notified") for m in after)
        mon = (await db.execute(select(JobMonitor).where(JobMonitor.student_id == st.id))).scalar_one()
        mon.last_run_at = None
        await db.commit()
        res = await run_monitor(RunContext(db=db), student_id=st.id)  # reads job text right after matching
        assert "new_jobs_considered" in res
        await db.rollback()


@pytest.mark.integration
async def test_enqueue_wakes_workers_only_after_commit(app_client):
    import asyncio

    from app.agents import orchestrator
    from app.core.db import SessionLocal
    from app.core.redis import get_redis

    s = await register(app_client)
    pubsub = get_redis().pubsub()
    await pubsub.subscribe(orchestrator.WAKE_CHANNEL)
    await pubsub.get_message(timeout=1.0)  # subscribe confirmation

    async def next_wake(wait_s=1.5):
        end = asyncio.get_running_loop().time() + wait_s
        while asyncio.get_running_loop().time() < end:
            m = await pubsub.get_message(ignore_subscribe_messages=True, timeout=0.2)
            if m:
                return m
        return None

    try:
        async with SessionLocal() as db:  # rolled back: no wake-up
            await orchestrator.enqueue(db, "career_report", {"student_id": s["user"]["id"]})
            await db.rollback()
        assert await next_wake() is None
        async with SessionLocal() as db:  # committed: workers are told at once
            await orchestrator.enqueue(db, "career_report", {"student_id": s["user"]["id"]})
            await db.commit()
        assert (await next_wake())["data"] == "1"
        async with SessionLocal() as db:  # a failed savepoint after the enqueue must not cancel the wake-up
            await orchestrator.enqueue(db, "career_report", {"student_id": s["user"]["id"]}, idempotency_key="sp-wake")
            sp = await db.begin_nested()
            await sp.rollback()
            await db.commit()
        assert (await next_wake())["data"] == "1"
    finally:
        await pubsub.unsubscribe(orchestrator.WAKE_CHANNEL)
        await pubsub.aclose()
        async with SessionLocal() as db:
            from sqlalchemy import delete

            from app.models import WorkflowRun

            await db.execute(delete(WorkflowRun).where(WorkflowRun.workflow == "career_report",
                                                       WorkflowRun.context["student_id"].astext == s["user"]["id"]))
            await db.commit()


class _DownPubSub:
    async def subscribe(self, *_):
        raise ConnectionError("redis is down")


class _DownRedis:
    def pubsub(self):
        return _DownPubSub()


async def test_worker_falls_back_to_polling_when_redis_is_down(monkeypatch, caplog):
    """No Redis: the wake listener logs and keeps going, and idle lanes still return on the poll interval."""
    import asyncio

    from app import worker

    monkeypatch.setattr(worker, "get_redis", lambda: _DownRedis())
    monkeypatch.setattr(worker.settings, "worker_poll_seconds", 0.2)
    worker._stop.clear()
    worker._wake.clear()
    listener = asyncio.create_task(worker.wake_listener())
    try:
        with caplog.at_level("WARNING", logger="talentpilot.worker"):
            await asyncio.sleep(0.05)
            assert not listener.done(), "wake listener must survive a Redis failure"
            assert "relying on polling" in caplog.text
        loop = asyncio.get_running_loop()
        t0 = loop.time()
        await asyncio.wait_for(worker._idle(), timeout=2)  # returns on the poll interval, never hangs
        assert 0.15 <= loop.time() - t0 < 1.0
        assert not listener.done()
    finally:
        listener.cancel()
        with pytest.raises(asyncio.CancelledError):
            await listener
        worker._wake.clear()


async def test_idle_returns_early_on_wake_or_stop(monkeypatch):
    import asyncio

    from app import worker

    monkeypatch.setattr(worker.settings, "worker_poll_seconds", 5.0)
    loop = asyncio.get_running_loop()
    for ev in (worker._wake, worker._stop):
        worker._wake.clear()
        worker._stop.clear()
        loop.call_later(0.05, ev.set)
        t0 = loop.time()
        await asyncio.wait_for(worker._idle(), timeout=2)
        assert loop.time() - t0 < 1.0
    worker._wake.clear()
    worker._stop.clear()


async def test_idle_returns_at_once_for_a_wake_missed_during_claim(monkeypatch):
    """A wake-up that arrives while a lane is busy in claim() (so not waiting on the event) is not slept through."""
    import asyncio

    from app import worker

    monkeypatch.setattr(worker.settings, "worker_poll_seconds", 5.0)
    worker._stop.clear()
    worker._wake.clear()
    gen = worker._wake_gen  # read before claim()
    monkeypatch.setattr(worker, "_wake_gen", gen + 1)  # the listener saw a publish meanwhile, and the event is clear again
    loop = asyncio.get_running_loop()
    t0 = loop.time()
    await asyncio.wait_for(worker._idle(gen), timeout=2)
    assert loop.time() - t0 < 0.5


@pytest.mark.integration
async def test_wake_listener_wakes_idle_lanes_through_redis(monkeypatch):
    """A publish on the wake channel ends an idle wait long before the poll interval."""
    import asyncio

    from app import worker
    from app.agents import orchestrator
    from app.core.redis import get_redis

    monkeypatch.setattr(worker.settings, "worker_poll_seconds", 10.0)
    worker._stop.clear()
    worker._wake.clear()
    listener = asyncio.create_task(worker.wake_listener())
    try:
        r = get_redis()
        for _ in range(50):  # wait until the listener has subscribed
            if (await r.pubsub_numsub(orchestrator.WAKE_CHANNEL))[0][1] > 0:
                break
            await asyncio.sleep(0.05)
        idle = asyncio.create_task(worker._idle())
        await asyncio.sleep(0.05)
        await r.publish(orchestrator.WAKE_CHANNEL, "1")
        await asyncio.wait_for(idle, timeout=3)
    finally:
        worker._stop.set()
        listener.cancel()
        with pytest.raises(asyncio.CancelledError):
            await listener
        worker._stop.clear()
        worker._wake.clear()
