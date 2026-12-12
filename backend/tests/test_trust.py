"""Scam detection, the offer-letter analyzer and signed skill evidence."""
import uuid
from datetime import UTC, datetime

import pytest

from app.core.config import settings
from app.services import evidence as ev
from app.services import offer, scam
from tests.conftest import PASSWORD, register, run_workflows
from tests.fixtures import resume_docx_bytes

DOCX = "application/vnd.openxmlformats-officedocument.wordprocessingml.document"

SCAM_MSG = ("Dear Candidate, Congratulations! You are selected for Data Entry Executive at TCS without any interview. "
            "To confirm your joining, pay the refundable security deposit of Rs. 2,500 to UPI hrdesk.tcs@ybl within 24 hours "
            "or the offer will be cancelled. Contact HR on WhatsApp only: wa.me/919999999999")

OFFER_LETTER = """Acme Software Solutions Private Limited

Dear Priya,
We are pleased to appoint you as Associate Software Engineer at our Bengaluru office. Your annual CTC will be Rs. 6,50,000.
Your date of joining is 5 January 2027. This offer is valid till 15 December 2026.

Salary breakup            Monthly      Annual
Basic                     21,667       2,60,000
HRA                       10,833       1,30,000
Special Allowance         9,083        1,09,000
Employer PF contribution  1,800        21,600
Gratuity                  1,042        12,500
Group health insurance    1,033        12,400
Performance bonus         5,417        65,000
Joining bonus             3,292        39,500
Total CTC                 54,167       6,50,000

You will be on probation for a period of 6 months. You are required to sign a service agreement to serve the company for a
minimum period of 2 years, failing which you will pay liquidated damages of Rs. 2,00,000.
The joining bonus must be repaid in full if you leave within 12 months.
Please submit your original certificates at joining, which will be retained by HR for the duration of the bond.
Either party may terminate employment with 90 days notice. This offer is subject to satisfactory background verification.
"""


# ------------------------------------------------------------------ unit: scam
def test_fee_scam_impersonating_a_brand_is_high_risk_with_reasons():
    r = scam.assess(SCAM_MSG, sender="tcs.hr.recruitment@gmail.com")
    assert r["level"] == "high" and r["score"] == 100
    codes = {s["code"] for s in r["signals"]}
    assert {"fee_request", "payment_channel", "no_interview", "free_mail", "pressure", "chat_only"} <= codes
    assert all(s["evidence"] for s in r["signals"])


def test_genuine_recruiter_mail_from_the_official_domain_is_low_risk():
    r = scam.assess("We'd like to schedule your interview for the SDE role. Please pick a slot: https://careers.tcs.com/slot",
                    sender="Talent Team <talent@tcs.com>", company="TCS")
    assert r["level"] == "low" and r["signals"] == []
    assert any("official domain" in n for n in r["notes"])


def test_lookalike_brand_domains_are_flagged():
    r = scam.assess("Apply now at https://tcs-careers-india.xyz/apply to join the team.", company="TCS")
    assert r["level"] == "medium"
    assert {s["code"] for s in r["signals"]} == {"lookalike_domain", "risky_tld"}
    assert scam.assess("Apply at https://www.infosys.com/careers today for this role.")["signals"] == []


def test_an_ordinary_job_post_is_not_flagged():
    text = ("We are hiring a Python developer with 2+ years of experience in Django and PostgreSQL. You will build APIs, "
            "write tests and review code. Competitive salary and health insurance. Apply through our careers page.")
    assert scam.assess(text, company="Acme")["level"] == "low"


# ------------------------------------------------------------------ unit: offer
def test_amounts_in_indian_formats():
    assert offer.parse_amount("Rs. 6,50,000") == 650_000
    assert offer.parse_amount("6.5 LPA") == 650_000
    assert offer.parse_amount("12 lakhs") == 1_200_000
    assert offer.parse_amount("1.2 crore") == 12_000_000


def test_new_regime_tax_with_rebate_and_marginal_relief():
    assert offer.income_tax(1_275_000) == 0  # taxable ₹12 lakh: fully rebated
    assert offer.income_tax(1_300_000) == 26_000  # marginal relief: tax can't exceed income above ₹12 lakh (+4% cess)
    assert offer.income_tax(2_000_000) == 192_400


def test_offer_breakdown_in_hand_and_risky_clauses():
    a = offer.analyze(OFFER_LETTER)
    assert a["company"] == "Acme Software Solutions" and a["role"] == "Associate Software Engineer"
    assert a["joining_date"] == "2027-01-05" and a["valid_until"] == "2026-12-15"
    assert a["ctc"] == {"annual": 650_000, "monthly": 54_167, "source": "stated"}
    assert a["breakdown"] == {"fixed": 499_000, "variable": 65_000, "employer_pf": 21_600, "gratuity": 12_500,
                              "insurance": 12_400, "one_time": 39_500, "esop": 0}
    # fixed 4,99,000 - PF 21,600 - PT 2,400 - tax 0 => 4,75,000 a year
    assert a["in_hand"]["monthly"] == 39_583 and a["in_hand"]["income_tax_annual"] == 0
    codes = {f["code"]: f["severity"] for f in a["flags"]}
    assert codes["service_bond"] == "high" and codes["original_documents"] == "high" and codes["notice_period"] == "high"
    assert codes["bonus_clawback"] == "medium" and codes["probation"] == "info" and codes["background_check"] == "info"
    assert "scam_risk" not in codes
    assert [f["severity"] for f in a["flags"]] == sorted((f["severity"] for f in a["flags"]), key=["high", "medium", "info"].index)


def test_an_offer_that_asks_for_money_is_flagged_as_a_scam():
    text = OFFER_LETTER + "\nTo confirm, pay a refundable security deposit of Rs. 5,000 within 24 hours."
    a = offer.analyze(text)
    assert a["scam"]["level"] == "high"
    assert a["flags"][0]["severity"] == "high" and any(f["code"] == "scam_risk" for f in a["flags"])


def test_an_offer_without_a_breakup_still_gets_an_estimate():
    a = offer.analyze("Dear Ravi,\nWe are pleased to offer you the position of Analyst. Your CTC will be 9 LPA. "
                      "Please confirm your acceptance by replying to this email at the earliest.")
    assert a["ctc"]["annual"] == 900_000 and a["in_hand"]["fixed_annual"] == 900_000
    assert any("treated as fixed pay" in x for x in a["in_hand"]["assumptions"])
    assert a["in_hand"]["monthly"] > 0


# ------------------------------------------------------------------ unit: evidence signing
def _session(**kw) -> dict:
    return {"id": str(uuid.uuid4()), "kind": "subject", "round_key": "technical_mcq", "subject_label": "Linux & Shell",
            "level_label": "Basic", "score": 80.0, "pass_mark": 70, "passed": True, "verdict": "Placed at Basic", "ai_used": False,
            "time_limit_sec": 900, "questions": 10, "tab_switches": 1, "paste_blocked": 0,
            "topics": [{"topic": "Linux & Shell", "score": 80, "n": 10}], "ended_at": "2026-12-10T10:00:00Z", **kw}


def test_badges_are_signed_and_tampering_is_detected():
    p = ev.build_payload(uuid.uuid4(), "Priya", _session(), datetime.now(UTC))
    assert p["assessment"]["title"] == "Linux & Shell" and p["conditions"]["time_limit_minutes"] == 15
    sig = ev.sign(p)
    assert ev.verify(p, sig, ev.key_id())
    assert not ev.verify({**p, "result": {**p["result"], "score": 99.0}}, sig, ev.key_id())
    assert not ev.verify(p, sig, "0000000000000000")


# ------------------------------------------------------------------ integration
@pytest.mark.integration
async def test_scam_check_needs_a_login_and_explains_the_risk(app_client):
    c = app_client
    assert (await c.post("/scam/check", json={"text": SCAM_MSG})).status_code == 401
    s = await register(c)
    r = (await c.post("/scam/check", headers=s["headers"], json={"text": SCAM_MSG, "sender": "hr.tcs@gmail.com"})).json()
    assert r["level"] == "high" and r["disclaimer"]


@pytest.mark.integration
async def test_offers_are_private_to_the_student(app_client):
    c = app_client
    s, other = await register(c), await register(c)
    o = (await c.post("/student/offers", headers=s["headers"], json={"text": OFFER_LETTER})).json()
    assert "text_enc" not in o and o["company_name"] == "Acme Software Solutions"
    assert o["analysis"]["in_hand"]["monthly"] == 39_583
    assert [x["id"] for x in (await c.get("/student/offers", headers=s["headers"])).json()] == [o["id"]]
    assert (await c.get(f"/student/offers/{o['id']}", headers=other["headers"])).status_code == 404
    assert (await c.patch(f"/student/offers/{o['id']}", headers=other["headers"], json={"status": "accepted"})).status_code == 404
    up = (await c.patch(f"/student/offers/{o['id']}", headers=s["headers"], json={"status": "accepted", "company_name": "Acme"})).json()
    assert up["status"] == "accepted" and up["analysis"]["company"] == "Acme"
    assert (await c.post("/student/offers", headers=s["headers"], json={"text": "too short"})).status_code == 422
    assert (await c.delete(f"/student/offers/{o['id']}", headers=s["headers"])).status_code == 200
    assert (await c.get("/student/offers", headers=s["headers"])).json() == []


@pytest.mark.integration
async def test_offer_upload_reads_the_document(app_client):
    from docx import Document
    import io

    c = app_client
    s = await register(c)
    doc = Document()
    for line in OFFER_LETTER.splitlines():
        doc.add_paragraph(line)
    buf = io.BytesIO()
    doc.save(buf)
    r = await c.post("/student/offers/upload", headers=s["headers"], files={"file": ("offer.docx", buf.getvalue(), DOCX)})
    assert r.status_code == 200, r.text
    assert r.json()["analysis"]["ctc"]["annual"] == 650_000 and r.json()["filename"] == "offer.docx"


@pytest.mark.integration
async def test_skill_badges_come_from_interviewforge_are_verifiable_and_revocable(app_client, monkeypatch):
    c = app_client
    s, other = await register(c), await register(c)
    done = _session()
    monkeypatch.setattr(settings, "forge_sso_secret", "f" * 48)

    async def fake(user_id, session_id=None):
        sessions = [done] if str(user_id) == s["user"]["id"] else []
        return {"linked": True, "sessions": [x for x in sessions if session_id in (None, x["id"])]}

    monkeypatch.setattr(ev, "fetch_sessions", fake)
    page = (await c.get("/student/evidence", headers=s["headers"])).json()
    assert page["linked"] and [x["id"] for x in page["available"]] == [done["id"]] and page["issued"] == []

    # Only the student's own InterviewForge results can be badged, and only once.
    assert (await c.post("/student/evidence", headers=other["headers"], json={"session_id": done["id"]})).status_code == 404
    b = (await c.post("/student/evidence", headers=s["headers"], json={"session_id": done["id"]})).json()
    assert b["status"] == "verified" and b["payload"]["result"]["score"] == 80.0 and b["payload"]["holder"] == s["user"]["full_name"]
    assert (await c.post("/student/evidence", headers=s["headers"], json={"session_id": done["id"]})).status_code == 409
    assert (await c.get("/student/evidence", headers=s["headers"])).json()["available"] == []

    # Anyone can verify, without logging in; the public key is published.
    v = (await c.get(f"/evidence/verify/{b['id']}")).json()
    assert v["status"] == "verified" and v["signature_valid"]
    pk = (await c.get("/evidence/public-key")).json()
    assert pk["algorithm"] == "Ed25519" and pk["key_id"] == v["key_id"]
    assert (await c.get(f"/evidence/verify/{uuid.uuid4()}")).status_code == 404

    assert (await c.patch(f"/student/evidence/{b['id']}", headers=other["headers"], json={"shared_with_employers": True})).status_code == 404
    assert (await c.patch(f"/student/evidence/{b['id']}", headers=s["headers"], json={"shared_with_employers": True})).json()["shared_with_employers"]
    r = (await c.post(f"/student/evidence/{b['id']}/revoke", headers=s["headers"])).json()
    assert r["status"] == "revoked" and not r["shared_with_employers"]
    v = (await c.get(f"/evidence/verify/{b['id']}")).json()
    assert v == {"id": b["id"], "status": "revoked", "revoked": True, "revoked_at": v["revoked_at"]}  # no result shown
    assert (await c.patch(f"/student/evidence/{b['id']}", headers=s["headers"], json={"shared_with_employers": True})).status_code == 400


@pytest.mark.integration
async def test_employers_see_shared_badges_only_while_consent_is_live(app_client, monkeypatch):
    c = app_client
    ag, emp = await register(c, "agency"), await register(c, "employer")
    tag = uuid.uuid4().hex[:8]
    inv = (await c.post("/agency/students", headers=ag["headers"], json={"email": f"badge.{tag}@example.com", "full_name": "Badge Student"})).json()
    st = (await c.post("/auth/accept-invite", json={"token": inv["invite_link"].split("token=")[1], "password": PASSWORD})).json()
    hs = {"Authorization": f"Bearer {st['access_token']}"}
    await c.post(f"/agency/students/{inv['student_id']}/resume", headers=ag["headers"], files={"file": ("cv.docx", resume_docx_bytes(), DOCX)})
    await run_workflows()
    req = (await c.post("/employer/requirements", headers=emp["headers"], json={
        "title": "Junior Python Developer", "required_skills": ["Python"], "min_degree": "bachelor"})).json()
    await c.post(f"/employer/requirements/{req['id']}/share", headers=emp["headers"], json={"agency_org_id": ag["user"]["org_id"]})
    await c.post(f"/agency/requirements/{req['id']}/match", headers=ag["headers"])
    entry = (await c.get(f"/agency/requirements/{req['id']}/shortlist", headers=ag["headers"])).json()[0]["id"]
    await c.post(f"/agency/shortlist/{entry}/request-consent", headers=ag["headers"])
    cons = [x for x in (await c.get("/student/consents", headers=hs)).json() if x["scope"] == "share_with_employer"][0]
    await c.post(f"/student/consents/{cons['id']}", headers=hs, json={"decision": "granted"})
    assert (await c.post(f"/agency/shortlist/{entry}/send-to-employer", headers=ag["headers"])).status_code == 200

    done = _session()
    monkeypatch.setattr(settings, "forge_sso_secret", "f" * 48)

    async def fake(user_id, session_id=None):
        return {"linked": True, "sessions": [done]}

    monkeypatch.setattr(ev, "fetch_sessions", fake)
    b = (await c.post("/student/evidence", headers=hs, json={"session_id": done["id"]})).json()
    cands = lambda: c.get(f"/employer/requirements/{req['id']}/candidates", headers=emp["headers"])  # noqa: E731
    assert (await cands()).json()[0]["skill_evidence"] == []  # not shared yet
    await c.patch(f"/student/evidence/{b['id']}", headers=hs, json={"shared_with_employers": True})
    shared = (await cands()).json()[0]["skill_evidence"]
    assert [x["id"] for x in shared] == [b["id"]] and shared[0]["status"] == "verified"
    await c.post(f"/student/consents/{cons['id']}", headers=hs, json={"decision": "revoked"})
    assert (await cands()).json() == []
