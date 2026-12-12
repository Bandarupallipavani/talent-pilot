"""Academic eligibility checks and the deadline radar."""
from datetime import UTC, date, datetime, timedelta

import pytest
from sqlalchemy import select

from app.services import eligibility as el
from app.services import radar
from tests.conftest import register, run_workflows
from tests.fixtures import JD_TEXT, resume_docx_bytes

DOCX = "application/vnd.openxmlformats-officedocument.wordprocessingml.document"
CAMPUS = ("Eligibility: B.Tech / B.E. (CSE, IT, ECE) 2026 batch only. Minimum 7.5 CGPA or 75% throughout, 60% in 10th and 12th. "
          "No active backlogs at the time of joining.")


# ------------------------------------------------------------------ unit: eligibility
def test_parse_campus_criteria():
    c = el.parse_criteria(CAMPUS)
    assert c["cgpa_min"] == 7.5 and c["years"] == [2026] and c["max_active_backlogs"] == 0
    assert set(c["branches"]) == {"cse", "it", "ece"}
    assert c["pct"]["10th"] == 60 and c["pct"]["12th"] == 60
    assert el.has_criteria(c) and not el.has_criteria(el.parse_criteria("We build great software with Python."))


def test_evaluate_marks_met_failed_and_unknown():
    c = el.parse_criteria(CAMPUS)
    ok = el.evaluate(c, {"cgpa": 8.2, "percentage_10": 90, "percentage_12": 88, "active_backlogs": 0, "graduation_year": 2026, "branch": "cse"})
    assert el.summarize(ok)["status"] == "eligible"
    bad = el.evaluate(c, {"cgpa": 7.0, "graduation_year": 2025, "branch": "mech"})
    s = el.summarize(bad)
    assert s["status"] == "not_eligible" and {"cgpa", "graduation_year", "branch"} <= set(s["failed"])
    assert "active_backlogs" in s["unknown"] and "percentage_10" in s["unknown"]


def test_resume_fills_missing_academics_and_is_flagged():
    prof = {"education": [{"degree": "B.Tech", "field": "Computer Science and Engineering", "degree_level": "bachelor",
                           "end_year": 2026, "grade": "8.7/10"}]}
    a = el.effective_academics({"active_backlogs": 0}, prof)
    assert a["cgpa"] == 8.7 and a["graduation_year"] == 2026 and a["branch"] == "cse"
    assert set(a["from_resume"]) == {"cgpa", "graduation_year", "branch"}
    rows = {r["key"]: r for r in el.evaluate(el.parse_criteria(CAMPUS), a)}
    assert "Taken from your resume" in rows["cgpa"]["note"]
    # Saved values win over the resume.
    assert el.effective_academics({"cgpa": 7.1}, prof)["cgpa"] == 7.1


def test_matching_treats_failed_academic_criteria_as_mandatory_gaps():
    from app.services.matching import CandidateFacts, RequirementFacts, match

    req = RequirementFacts(title="Graduate Engineer Trainee", required_skills=["python"], preferred_skills=[],
                           academic=el.parse_criteria(CAMPUS))
    base = dict(skills={"python"}, degree_level="bachelor", fields=["computer science"], experience_months=0)
    r = match(CandidateFacts(**base, academics={"cgpa": 6.5, "graduation_year": 2026, "branch": "cse", "active_backlogs": 0,
                                                "percentage_10": 80, "percentage_12": 80}), req)
    assert not r["eligible"] and any("CGPA" in g for g in r["mandatory_gaps"])
    r2 = match(CandidateFacts(**base, academics={"cgpa": 8.5, "graduation_year": 2026, "branch": "cse", "active_backlogs": 0,
                                                 "percentage_10": 80, "percentage_12": 80}), req)
    assert r2["eligible"]


# ------------------------------------------------------------------ unit: radar
def test_find_deadline_in_postings():
    today = date(2026, 12, 12)
    assert radar.find_deadline("Last date to apply: 20 December 2026.", today) == date(2026, 12, 20)
    assert radar.find_deadline("Applications close on 15/01/2027", today) == date(2027, 1, 15)
    assert radar.find_deadline("Apply by Jan 5, 2027", today) == date(2027, 1, 5)
    assert radar.find_deadline("Founded on 3 March 2001. Great team.", today) is None
    assert radar.find_deadline("Last date: 1 Jan 2020", today) is None  # too old to be this posting's deadline


def test_buckets_and_calendar_export():
    now = datetime(2026, 12, 12, 6, 0, tzinfo=UTC)  # 11:30 IST
    def it(due, all_day=False, done=False, key="custom:1"):
        return {"key": key, "kind": "test", "kind_label": "Test / assessment", "title": "Aptitude test, round 1; online",
                "subtitle": "", "due_at": due.isoformat(), "all_day": all_day, "link": "/student/radar", "done": done, "notes": None}
    assert radar.bucket(it(now - timedelta(hours=1)), now) == "overdue"
    assert radar.bucket(it(radar.end_of_day(date(2026, 12, 12)), all_day=True), now) == "today"
    assert radar.bucket(it(now + timedelta(days=3)), now) == "this_week"
    assert radar.bucket(it(now + timedelta(days=30)), now) == "later"
    assert radar.bucket(it(now + timedelta(days=3), done=True), now) == "done"
    ics = radar.to_ics([it(now + timedelta(days=2)), it(radar.end_of_day(date(2026, 12, 20)), all_day=True, key="app:2"),
                        it(now, done=True, key="custom:3")], "https://talentpilot.example")
    assert ics.startswith("BEGIN:VCALENDAR\r\n") and ics.endswith("END:VCALENDAR\r\n")
    assert ics.count("BEGIN:VEVENT") == 2 and "DTSTART;VALUE=DATE:20261220" in ics
    assert "SUMMARY:Aptitude test\\, round 1\\; online" in ics
    assert all(len(line.encode()) <= 75 for line in ics.split("\r\n"))


# ------------------------------------------------------------------ integration
async def _student(c) -> dict:
    s = await register(c)
    r = await c.post("/student/resumes", headers=s["headers"], files={"file": ("cv.docx", resume_docx_bytes(), DOCX)})
    assert r.status_code == 200, r.text
    await run_workflows()
    return s


@pytest.mark.integration
async def test_academics_drive_job_eligibility(app_client):
    c = app_client
    emp = await register(c, "employer")
    job_id = (await c.post("/employer/jobs", headers=emp["headers"], json={
        "title": "Graduate Engineer Trainee", "description": JD_TEXT + "\n" + CAMPUS})).json()["id"]
    await run_workflows()
    s = await _student(c)
    acad = (await c.get("/student/academics", headers=s["headers"])).json()
    assert acad["effective"]["cgpa"] == 8.7 and "cgpa" in acad["from_resume"]
    d = (await c.get(f"/student/jobs/{job_id}", headers=s["headers"])).json()
    assert d["academic_eligibility"]["status"] == "needs_info"  # backlogs and school marks are unknown
    r = await c.put("/student/academics", headers=s["headers"], json={"active_backlogs": 0, "percentage_10": 92, "percentage_12": 55})
    assert r.status_code == 200 and r.json()["saved"]["percentage_12"] == 55
    await run_workflows()
    d = (await c.get(f"/student/jobs/{job_id}", headers=s["headers"])).json()
    assert d["academic_eligibility"]["status"] == "not_eligible" and d["academic_eligibility"]["failed"] == ["percentage_12"]
    assert d["match"]["eligible"] is False and any("12th" in g for g in d["match"]["mandatory_gaps"])
    bad = await c.put("/student/academics", headers=s["headers"], json={"active_backlogs": 2, "backlog_history": 1})
    assert bad.status_code == 422
    assert (await c.put("/student/academics", headers=s["headers"], json={"branch": "astrology"})).status_code == 422


@pytest.mark.integration
async def test_deadlines_crud_radar_and_reminders(app_client):
    from app.core.db import SessionLocal
    from app.models import Notification, Student

    c = app_client
    s = await register(c)
    other = await register(c)
    soon = (datetime.now(radar.TZ) + timedelta(days=2)).date()
    r = await c.post("/student/deadlines", headers=s["headers"], json={"title": "Infosys aptitude test", "kind": "test",
                                                                        "due_date": soon.isoformat(), "due_time": "10:30"})
    assert r.status_code == 200, r.text
    did = r.json()["id"]
    assert r.json()["all_day"] is False
    assert (await c.post("/student/deadlines", headers=s["headers"], json={"title": "x", "due_date": soon.isoformat(),
                                                                            "link": "javascript:alert(1)"})).status_code == 422
    rad = (await c.get("/student/radar", headers=s["headers"])).json()
    item = next(i for i in rad["items"] if i["key"] == f"custom:{did}")
    assert item["editable"] and item["bucket"] in ("this_week", "today")
    # Others can't see or touch it.
    assert (await c.patch(f"/student/deadlines/{did}", headers=other["headers"], json={"done": True})).status_code == 404
    assert not any(i["key"] == f"custom:{did}" for i in (await c.get("/student/radar", headers=other["headers"])).json()["items"])
    # Calendar export.
    ics = await c.get("/student/radar.ics", headers=s["headers"])
    assert ics.status_code == 200 and "Infosys aptitude test" in ics.text and ics.headers["content-type"].startswith("text/calendar")
    # Reminders are sent once per stage.
    async with SessionLocal() as db:
        st = (await db.execute(select(Student).where(Student.user_id == s["user"]["id"]))).scalar_one()
        assert await radar.send_reminders(db) >= 1
        assert await radar.send_reminders(db) == 0
        await db.commit()
        notes = (await db.execute(select(Notification).where(Notification.user_id == st.user_id, Notification.kind == "deadline"))).scalars().all()
        assert any(n.title == "Infosys aptitude test" and "3 days" in n.body for n in notes)
    # Marking it done removes it from reminders; moving the date re-arms them.
    r = await c.patch(f"/student/deadlines/{did}", headers=s["headers"], json={"done": True})
    assert r.json()["done_at"]
    r = await c.patch(f"/student/deadlines/{did}", headers=s["headers"], json={"done": False, "all_day": True})
    assert r.json()["all_day"] is True and r.json()["done_at"] is None
    assert (await c.delete(f"/student/deadlines/{did}", headers=s["headers"])).status_code == 200
    assert not any(i["key"] == f"custom:{did}" for i in (await c.get("/student/radar", headers=s["headers"])).json()["items"])


@pytest.mark.integration
async def test_application_and_posting_deadlines_appear_on_the_radar(app_client):
    c = app_client
    emp = await register(c, "employer")
    close = (datetime.now(radar.TZ) + timedelta(days=5)).date()
    desc = JD_TEXT + f"\nLast date to apply: {close:%d %B %Y}."
    job_id = (await c.post("/employer/jobs", headers=emp["headers"], json={"title": "Python Developer", "description": desc})).json()["id"]
    await run_workflows()
    s = await _student(c)
    d = (await c.get(f"/student/jobs/{job_id}", headers=s["headers"])).json()
    assert d["closing_date"] and d["closing_date"]["source"] == "description"
    tracked = await c.post(f"/student/radar/track-job/{job_id}", headers=s["headers"])
    assert tracked.status_code == 200 and tracked.json()["kind"] == "application"
    again = await c.post(f"/student/radar/track-job/{job_id}", headers=s["headers"])
    assert again.json()["id"] == tracked.json()["id"]
    await c.post("/student/applications", headers=s["headers"], json={"job_id": job_id})
    await run_workflows()
    items = (await c.get("/student/radar", headers=s["headers"])).json()["items"]
    # Tracked once, not again from the application or the match.
    hits = [i for i in items if job_id in (i["link"] or "") or i["key"].startswith("app:")]
    assert len(hits) == 1 and hits[0]["key"].startswith("custom:")
    assert datetime.fromisoformat(hits[0]["due_at"]).astimezone(radar.TZ).date() == close
