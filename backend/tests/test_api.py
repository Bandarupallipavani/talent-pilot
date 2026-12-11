"""Integration tests through the real ASGI app, Postgres (isolated test DB) and Redis (DB 15)."""
import uuid
from datetime import UTC, datetime, timedelta

import pytest
from sqlalchemy import select

from tests.conftest import PASSWORD, register, run_workflows
from tests.fixtures import JD_TEXT, resume_docx_bytes, resume_pdf_bytes

pytestmark = pytest.mark.integration
DOCX = "application/vnd.openxmlformats-officedocument.wordprocessingml.document"


async def _student_with_resume(c) -> dict:
    s = await register(c)
    r = await c.post("/student/resumes", headers=s["headers"], files={"file": ("cv.docx", resume_docx_bytes(), DOCX)})
    assert r.status_code == 200, r.text
    await run_workflows()
    me = (await c.get("/student/me", headers=s["headers"])).json()
    assert me["profile"]["skills"], "resume should have been parsed"
    s["student_id"] = me["student"]["id"]
    return s


# ------------------------------------------------------------------ auth
async def test_register_validation(app_client):
    c = app_client
    r = await c.post("/auth/register", json={"email": "weak@example.com", "password": "short", "full_name": "Weak Pw"})
    assert r.status_code == 422
    s = await register(c)
    dup = await c.post("/auth/register", json={"email": s["email"], "password": PASSWORD, "full_name": "Dup User"})
    assert dup.status_code == 409


async def test_login_lockout_after_repeated_failures(app_client):
    c = app_client
    s = await register(c)
    for _ in range(5):
        assert (await c.post("/auth/login", json={"email": s["email"], "password": "Wrong#Pass!2026"})).status_code == 401
    locked = await c.post("/auth/login", json={"email": s["email"], "password": PASSWORD})
    assert locked.status_code == 423


async def test_refresh_rotation_and_reuse_detection(app_client):
    c = app_client
    s = await register(c)
    r1 = await c.post("/auth/refresh", json={"refresh_token": s["refresh_token"]})
    assert r1.status_code == 200
    # replaying the old token is detected...
    assert (await c.post("/auth/refresh", json={"refresh_token": s["refresh_token"]})).status_code == 401
    # ...and revokes the whole session family, including the rotated token
    assert (await c.post("/auth/refresh", json={"refresh_token": r1.json()["refresh_token"]})).status_code == 401


async def test_web_session_uses_httponly_refresh_cookie(app_client):
    import httpx

    from app.main import app

    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test/api") as web:
        s = await register(web)
        cookie = web.cookies.get("tp_refresh")
        assert cookie and cookie == s["refresh_token"]
        r = await web.post("/auth/refresh")  # no body: the browser sends the cookie
        assert r.status_code == 200 and r.json()["access_token"]
        assert web.cookies.get("tp_refresh") != cookie  # rotated
        await web.post("/auth/logout")
        assert (await web.post("/auth/refresh")).status_code == 401


async def test_unauthenticated_and_wrong_role(app_client):
    c = app_client
    assert (await c.get("/student/me")).status_code == 401
    s = await register(c)
    e = await register(c, "employer")
    assert (await c.get("/admin/overview", headers=s["headers"])).status_code == 403
    assert (await c.get("/agency/dashboard", headers=s["headers"])).status_code == 403
    assert (await c.get("/agency/dashboard", headers=e["headers"])).status_code == 403
    assert (await c.get("/student/me", headers=e["headers"])).status_code == 403


async def test_data_export_and_account_deletion(app_client):
    c = app_client
    s = await register(c)
    exp = await c.get("/auth/export", headers=s["headers"])
    assert exp.status_code == 200 and exp.json()["user"]["email"] == s["email"]
    assert (await c.request("DELETE", "/auth/me", headers=s["headers"], json={"password": PASSWORD, "confirm": "DELETE"})).status_code == 200
    assert (await c.post("/auth/login", json={"email": s["email"], "password": PASSWORD})).status_code == 401


# ------------------------------------------------------------------ uploads
async def test_upload_rejects_disguised_and_duplicate_files(app_client):
    c = app_client
    s = await register(c)
    bad = await c.post("/student/resumes", headers=s["headers"], files={"file": ("cv.pdf", b"MZ\x90\x00" * 50, "application/pdf")})
    assert bad.status_code == 415
    pdf = resume_pdf_bytes()  # generated PDFs embed a timestamp, so reuse the exact same bytes
    ok = await c.post("/student/resumes", headers=s["headers"], files={"file": ("cv.pdf", pdf, "application/pdf")})
    assert ok.status_code == 200
    dup = await c.post("/student/resumes", headers=s["headers"], files={"file": ("renamed.pdf", pdf, "application/pdf")})
    assert dup.status_code == 409


async def test_resume_onboarding_builds_profile(app_client):
    s = await _student_with_resume(app_client)
    me = (await app_client.get("/student/me", headers=s["headers"])).json()
    assert me["profile"]["highest_degree"] == "bachelor"
    assert me["profile"]["completeness"] >= 80


# ------------------------------------------------------------------ application approval gating
async def test_application_requires_explicit_student_approval(app_client):
    c = app_client
    emp = await register(c, "employer")
    job = await c.post("/employer/jobs", headers=emp["headers"], json={
        "title": "Junior Python Developer (Fresher)", "description": JD_TEXT, "location": "Hyderabad", "work_mode": "hybrid",
        "employment_type": "full_time"})
    assert job.status_code == 200, job.text
    job_id = job.json()["id"]
    s = await _student_with_resume(c)
    r = await c.post("/student/applications", headers=s["headers"], json={"job_id": job_id})
    assert r.status_code == 200 and r.json()["queued"]
    assert "waiting_approval" in await run_workflows()
    app = (await c.get("/student/applications", headers=s["headers"])).json()[0]
    assert app["approval_status"] == "pending"
    # nothing can be marked submitted / advanced before approval
    assert (await c.post(f"/student/applications/{app['id']}/submitted", headers=s["headers"], json={})).status_code == 400
    assert (await c.post(f"/student/applications/{app['id']}/stage", headers=s["headers"],
                         json={"status": "shortlisted"})).status_code == 400
    # another student cannot touch it
    other = await register(c)
    assert (await c.post(f"/student/applications/{app['id']}/approve", headers=other["headers"])).status_code == 404
    assert (await c.post(f"/student/applications/{app['id']}/approve", headers=s["headers"])).status_code == 200
    assert "completed" in await run_workflows()
    sub = await c.post(f"/student/applications/{app['id']}/submitted", headers=s["headers"], json={"confirmation_ref": "ABC-1"})
    assert sub.status_code == 200 and sub.json()["status"] == "applied"
    detail = (await c.get(f"/student/applications/{app['id']}", headers=s["headers"])).json()
    assert [h["to_status"] for h in detail["history"]][-1] == "applied"


async def test_ats_endpoints_carry_disclaimer_and_stay_truthful(app_client):
    c = app_client
    emp = await register(c, "employer")
    job_id = (await c.post("/employer/jobs", headers=emp["headers"], json={
        "title": "Backend Developer", "description": JD_TEXT + "\nRequired: Kubernetes in production.", "work_mode": "remote"})).json()["id"]
    s = await _student_with_resume(c)
    a = await c.post(f"/student/jobs/{job_id}/ats", headers=s["headers"])
    assert a.status_code == 200 and "estimate" in a.json()["disclaimer"].lower()
    o = (await c.post(f"/student/jobs/{job_id}/optimize", headers=s["headers"])).json()
    assert "Kubernetes" in o["analysis"]["keyword_report"]["missing_unsupported"]
    v = (await c.get(f"/student/versions/{o['version']['id']}", headers=s["headers"])).json()
    assert "Kubernetes" not in str(v["version"]["content"])
    pdf = await c.get(f"/student/versions/{o['version']['id']}/download", headers=s["headers"], params={"fmt": "pdf"})
    docx = await c.get(f"/student/versions/{o['version']['id']}/download", headers=s["headers"], params={"fmt": "docx"})
    assert pdf.content[:4] == b"%PDF" and docx.content[:2] == b"PK"


# ------------------------------------------------------------------ agency, consent, tenant isolation, employer
async def test_agency_consent_and_tenant_isolation(app_client):
    c = app_client
    a1, a2 = await register(c, "agency"), await register(c, "agency")
    tag = uuid.uuid4().hex[:8]
    inv = (await c.post("/agency/students", headers=a1["headers"], json={"email": f"inv.{tag}@example.com",
                                                                          "full_name": "Invited Student"})).json()
    assert inv["invite_email"] == "not_configured" and inv["invite_link"]  # honest: no SMTP configured
    sid = inv["student_id"]
    tok = inv["invite_link"].split("token=")[1]
    st = (await c.post("/auth/accept-invite", json={"token": tok, "password": PASSWORD})).json()
    hs = {"Authorization": f"Bearer {st['access_token']}"}
    # isolation: the other agency sees nothing
    assert (await c.get(f"/agency/students/{sid}", headers=a2["headers"])).status_code in (403, 404)
    up = await c.post(f"/agency/students/{sid}/resume", headers=a1["headers"], files={"file": ("cv.docx", resume_docx_bytes(), DOCX)})
    assert up.status_code == 200
    await run_workflows()

    comp = (await c.post("/agency/companies", headers=a1["headers"], json={"name": f"Client {tag}"})).json()
    contact = (await c.post("/agency/contacts", headers=a1["headers"], json={"name": "HR Person", "email": f"hr.{tag}@example.com",
                                                                            "company_id": comp["id"]})).json()
    req = (await c.post("/agency/requirements", headers=a1["headers"], json={
        "title": "Junior Python Developer", "required_skills": ["Python", "Django"], "min_degree": "bachelor",
        "min_experience_years": 0, "company_id": comp["id"], "hr_contact_id": contact["id"]})).json()
    assert (await c.get(f"/agency/requirements/{req['id']}", headers=a2["headers"])).status_code in (403, 404)
    await c.post(f"/agency/requirements/{req['id']}/match", headers=a1["headers"])
    sl = (await c.get(f"/agency/requirements/{req['id']}/shortlist", headers=a1["headers"])).json()
    assert sl and sl[0]["eligible"]
    entry = sl[0]["id"]

    blocked = (await c.post(f"/agency/requirements/{req['id']}/outreach", headers=a1["headers"], json={"shortlist_ids": [entry]})).json()
    assert blocked["draft_id"] is None and "consent" in blocked["blocked"][0]["reason"].lower()
    # employer-facing stages and interviews need the student's sharing consent first
    for status in ("employer_review", "interview", "selected", "placed"):
        assert (await c.patch(f"/agency/shortlist/{entry}", headers=a1["headers"], json={"status": status})).status_code == 403
    iv = {"shortlist_id": entry, "title": "Tech round", "scheduled_at": "2030-01-01T10:00:00Z"}
    assert (await c.post("/agency/interviews", headers=a1["headers"], json=iv)).status_code == 403

    await c.post(f"/agency/shortlist/{entry}/request-consent", headers=a1["headers"])
    share = [x for x in (await c.get("/student/consents", headers=hs)).json() if x["scope"] == "share_with_employer"][0]
    await c.post(f"/student/consents/{share['id']}", headers=hs, json={"decision": "granted"})
    drafted = (await c.post(f"/agency/requirements/{req['id']}/outreach", headers=a1["headers"], json={"shortlist_ids": [entry]})).json()
    assert drafted["draft_id"]
    assert (await c.post("/agency/interviews", headers=a1["headers"], json=iv)).status_code == 200
    draft = (await c.get(f"/email/drafts/{drafted['draft_id']}", headers=a1["headers"])).json()
    assert draft["status"] == "pending_approval"  # never sent without a human approving it
    assert f"inv.{tag}@example.com" not in draft["body"]  # no candidate contact details in outreach
    # the other agency can't read or approve the draft
    assert (await c.get(f"/email/drafts/{drafted['draft_id']}", headers=a2["headers"])).status_code == 404
    sent = (await c.post(f"/email/drafts/{drafted['draft_id']}/approve", headers=a1["headers"])).json()
    assert sent["result"]["status"] == "not_configured"  # never claims an unconfigured channel delivered

    # a contact marked do-not-contact is never emailed
    await c.patch(f"/agency/contacts/{contact['id']}", headers=a1["headers"], json={**{k: contact[k] for k in ("name", "email", "company_id")}, "status": "do_not_contact"})
    dnc = await c.post(f"/agency/requirements/{req['id']}/outreach", headers=a1["headers"], json={"shortlist_ids": [entry]})
    assert dnc.status_code == 400 and "do-not-contact" in dnc.json()["detail"]
    assert (await c.post(f"/agency/requirements/{req['id']}/follow-up", headers=a1["headers"])).status_code == 400
    await c.patch(f"/agency/contacts/{contact['id']}", headers=a1["headers"], json={**{k: contact[k] for k in ("name", "email", "company_id")}, "status": "active"})

    # revoking consent blocks a later send even of an already-approved-able draft
    await c.post(f"/student/consents/{share['id']}", headers=hs, json={"decision": "revoked"})
    again = (await c.post(f"/agency/requirements/{req['id']}/outreach", headers=a1["headers"], json={"shortlist_ids": [entry]})).json()
    assert again["draft_id"] is None


async def test_ineligible_candidates_are_never_advanced(app_client):
    c = app_client
    a1 = await register(c, "agency")
    tag = uuid.uuid4().hex[:8]
    inv = (await c.post("/agency/students", headers=a1["headers"], json={"email": f"in2.{tag}@example.com", "full_name": "Second Student"})).json()
    await c.post(f"/agency/students/{inv['student_id']}/resume", headers=a1["headers"], files={"file": ("cv.pdf", resume_pdf_bytes(), "application/pdf")})
    await run_workflows()
    req = (await c.post("/agency/requirements", headers=a1["headers"], json={
        "title": "Senior Platform Engineer", "required_skills": ["Kubernetes", "Go", "Terraform"], "min_experience_years": 5})).json()
    await c.post(f"/agency/requirements/{req['id']}/match", headers=a1["headers"])
    sl = (await c.get(f"/agency/requirements/{req['id']}/shortlist", headers=a1["headers"])).json()
    assert sl and not sl[0]["eligible"]
    assert (await c.post(f"/agency/shortlist/{sl[0]['id']}/request-consent", headers=a1["headers"])).status_code == 400
    for status in ("selected", "interview", "placed"):
        assert (await c.patch(f"/agency/shortlist/{sl[0]['id']}", headers=a1["headers"], json={"status": status})).status_code == 400


async def test_employer_sees_only_consented_shared_candidates(app_client):
    c = app_client
    ag, emp, emp2 = await register(c, "agency"), await register(c, "employer"), await register(c, "employer")
    tag = uuid.uuid4().hex[:8]
    inv = (await c.post("/agency/students", headers=ag["headers"], json={"email": f"in3.{tag}@example.com", "full_name": "Third Student"})).json()
    st = (await c.post("/auth/accept-invite", json={"token": inv["invite_link"].split("token=")[1], "password": PASSWORD})).json()
    hs = {"Authorization": f"Bearer {st['access_token']}"}
    await c.post(f"/agency/students/{inv['student_id']}/resume", headers=ag["headers"], files={"file": ("cv.docx", resume_docx_bytes(), DOCX)})
    await run_workflows()
    req = (await c.post("/employer/requirements", headers=emp["headers"], json={
        "title": "Junior Python Developer", "required_skills": ["Python"], "min_degree": "bachelor"})).json()
    # other employer cannot see or share it
    assert (await c.get(f"/employer/requirements/{req['id']}/candidates", headers=emp2["headers"])).status_code == 404
    await c.post(f"/employer/requirements/{req['id']}/share", headers=emp["headers"], json={"agency_org_id": ag["user"]["org_id"]})
    await c.post(f"/agency/requirements/{req['id']}/match", headers=ag["headers"])
    entry = (await c.get(f"/agency/requirements/{req['id']}/shortlist", headers=ag["headers"])).json()[0]["id"]
    assert (await c.post(f"/agency/shortlist/{entry}/send-to-employer", headers=ag["headers"])).status_code == 403
    assert (await c.get(f"/employer/requirements/{req['id']}/candidates", headers=emp["headers"])).json() == []
    await c.post(f"/agency/shortlist/{entry}/request-consent", headers=ag["headers"])
    cons = [x for x in (await c.get("/student/consents", headers=hs)).json() if x["scope"] == "share_with_employer"][0]
    await c.post(f"/student/consents/{cons['id']}", headers=hs, json={"decision": "granted"})
    assert (await c.post(f"/agency/shortlist/{entry}/send-to-employer", headers=ag["headers"])).status_code == 200
    cands = (await c.get(f"/employer/requirements/{req['id']}/candidates", headers=emp["headers"])).json()
    assert len(cands) == 1
    assert "email" not in cands[0]["profile"] and "phone" not in cands[0]["profile"]
    dec = {"status": "employer_review", "feedback": "Strong fundamentals"}
    assert (await c.post(f"/employer/candidates/{entry}/decision", headers=emp["headers"], json=dec)).status_code == 200
    assert (await c.post(f"/employer/candidates/{entry}/decision", headers=emp2["headers"], json=dec)).status_code == 404
    early = {"shortlist_id": entry, "title": "Screening", "scheduled_at": "2030-01-01T09:00:00Z"}
    assert (await c.post("/employer/interviews", headers=emp["headers"], json=early)).status_code == 200
    ivs = (await c.get("/employer/interviews", headers=emp["headers"])).json()
    assert ivs[0]["consent_active"] and ivs[0]["candidate_name"]
    assert (await c.get("/employer/dashboard", headers=emp["headers"])).json()["candidates_received"] == 1
    await c.post(f"/student/consents/{cons['id']}", headers=hs, json={"decision": "revoked"})
    assert (await c.get(f"/employer/requirements/{req['id']}/candidates", headers=emp["headers"])).json() == []
    # the employer keeps its own interview record, but no longer learns who it was with
    ivs = (await c.get("/employer/interviews", headers=emp["headers"])).json()
    assert not ivs[0]["consent_active"] and ivs[0]["candidate_name"] is None and ivs[0]["student_id"] is None
    assert (await c.get("/employer/dashboard", headers=emp["headers"])).json()["candidates_received"] == 0
    assert [x["candidates"] for x in (await c.get("/employer/requirements", headers=emp["headers"])).json()] == [0]
    # after revocation the employer can no longer act on the candidate either
    assert (await c.post(f"/employer/candidates/{entry}/decision", headers=emp["headers"], json=dec)).status_code == 404
    iv = {"shortlist_id": entry, "title": "Onsite", "scheduled_at": "2030-01-01T10:00:00Z"}
    assert (await c.post("/employer/interviews", headers=emp["headers"], json=iv)).status_code == 404


# ------------------------------------------------------------------ workflow engine
async def test_enqueue_is_idempotent_and_interactive_work_is_prioritized():
    from app.agents import orchestrator
    from app.core.db import SessionLocal
    from app.models import WorkflowRun

    key = f"test-idem-{uuid.uuid4().hex}"
    async with SessionLocal() as db:
        await run_workflows()  # drain anything left by earlier tests
        bg = await orchestrator.enqueue(db, "job_monitor", {"student_id": str(uuid.uuid4())}, idempotency_key=key + "-bg")
        first = await orchestrator.enqueue(db, "job_rematch", {"student_id": str(uuid.uuid4())}, idempotency_key=key)
        second = await orchestrator.enqueue(db, "job_rematch", {"student_id": str(uuid.uuid4())}, idempotency_key=key)
        await db.commit()
        assert first and second is None
        claimed = await orchestrator.claim(db, interactive_only=True)
        assert claimed.id == first  # lane 0 only takes interactive work
        assert await orchestrator.claim(db, interactive_only=True) is None
        claimed_bg = await orchestrator.claim(db)
        assert claimed_bg.id == bg
        for rid in (first, bg):
            await db.execute(WorkflowRun.__table__.update().where(WorkflowRun.id == rid).values(status="cancelled"))
        await db.commit()


async def test_failing_step_retries_with_backoff_then_fails():
    from app.agents import orchestrator
    from app.core.db import SessionLocal
    from app.models import WorkflowRun

    async def boom(ctx, c):
        raise RuntimeError("transient outage")

    orchestrator.WORKFLOWS["test_boom"] = [orchestrator.Step("boom", "job_discovery", boom)]
    try:
        async with SessionLocal() as db:
            rid = await orchestrator.enqueue(db, "test_boom", {}, max_attempts=2)
            await db.commit()
        assert await orchestrator.execute(rid) == "queued"
        async with SessionLocal() as db:
            run = await db.get(WorkflowRun, rid)
            assert run.attempts == 1 and run.next_attempt_at > datetime.now(UTC) + timedelta(seconds=30)
            assert "transient outage" in run.error
        assert await orchestrator.execute(rid) == "failed"
    finally:
        orchestrator.WORKFLOWS.pop("test_boom", None)


async def test_stale_locked_run_is_recovered():
    from app.agents import orchestrator
    from app.core.db import SessionLocal
    from app.models import WorkflowRun

    async with SessionLocal() as db:
        await run_workflows()
        rid = await orchestrator.enqueue(db, "job_rematch", {"student_id": str(uuid.uuid4())})
        await db.execute(WorkflowRun.__table__.update().where(WorkflowRun.id == rid).values(
            status="running", locked_by="dead-worker", locked_at=datetime.now(UTC) - timedelta(hours=1)))
        await db.commit()
        claimed = await orchestrator.claim(db)
        assert claimed and claimed.id == rid and claimed.locked_by != "dead-worker"
        await db.execute(WorkflowRun.__table__.update().where(WorkflowRun.id == rid).values(status="cancelled"))
        await db.commit()


# ------------------------------------------------------------------ misc security
async def test_csv_export_neutralizes_formulas():
    from app.api.common import csv_response

    resp = csv_response("x.csv", ["name"], [["=HYPERLINK(\"http://evil\")"], ["+1+1"], ["@SUM(A1)"], ["\tcmd"], ["safe"]])
    body = "".join([chunk async for chunk in resp.body_iterator])
    lines = body.splitlines()[1:]
    assert all(line.startswith(("'", '"\'')) for line in lines[:4]) and lines[4] == "safe"


async def test_credits_exhaustion_returns_402(app_client):
    from app.core.db import SessionLocal
    from app.models import Subscription

    c = app_client
    s = await register(c)
    async with SessionLocal() as db:
        sub = (await db.execute(select(Subscription).where(Subscription.org_id == uuid.UUID(s["user"]["org_id"])))).scalar_one()
        sub.credits_remaining = 0
        await db.commit()
    emp = await register(c, "employer")
    job_id = (await c.post("/employer/jobs", headers=emp["headers"], json={"title": "Python Developer", "description": JD_TEXT})).json()["id"]
    r = await c.post(f"/student/jobs/{job_id}/optimize", headers=s["headers"])
    assert r.status_code == 402


async def test_security_headers_present(app_client):
    r = await app_client.get("/health")
    assert r.headers["x-content-type-options"] == "nosniff" and r.headers["x-frame-options"] == "DENY"
