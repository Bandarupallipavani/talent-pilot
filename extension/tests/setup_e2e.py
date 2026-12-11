"""Create the data an end-to-end extension test needs, through the real TalentPilot API.

Run from backend/:  .venv/bin/python ../extension/tests/setup_e2e.py
Needs the dev stack (API + worker + web on :3491) and the fixture server on :3599. Prints JSON for the browser test.

The fixture forms live on 127.0.0.1, which the Application agent doesn't treat as Greenhouse/Lever, so after the agent
prepares each application this script runs the same form parsers + answer planner on the fixture's form definitions
(exactly what the agent does for a live Greenhouse/Lever job) and stores the result.
"""
import asyncio
import json
import sys
import time
import uuid
from pathlib import Path

import httpx

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "backend"))
from app.agents.profile_io import get_profile, profile_to_dict  # noqa: E402
from app.core.db import SessionLocal  # noqa: E402
from app.models import Application, Job, Student, User  # noqa: E402
from app.services import apply_forms  # noqa: E402
from tests.fixtures import JD_TEXT, resume_docx_bytes  # noqa: E402

API = "http://127.0.0.1:3491/api"
FIX = "http://127.0.0.1:3599"
PW = "E2e#Extension!2026"
c = httpx.Client(base_url=API, timeout=60)


def ok(r, code=200):
    assert r.status_code == code, f"{r.request.method} {r.request.url} -> {r.status_code} {r.text[:300]}"
    return r.json()


def wait(pred, what, timeout=120):
    t = time.time()
    while time.time() - t < timeout:
        v = pred()
        if v:
            return v
        time.sleep(1.5)
    raise TimeoutError(what)


tag = uuid.uuid4().hex[:6]
st = ok(c.post("/auth/register", json={"email": f"e2e.{tag}@example.com", "password": PW, "full_name": "Asha Rao"}))
sh = {"Authorization": f"Bearer {st['access_token']}"}
ok(c.patch("/student/me", headers=sh, json={"phone": "+91 90000 12345", "location": "Hyderabad, India",
                                              "linkedin_url": "https://www.linkedin.com/in/asha-rao-e2e"}))
up = ok(c.post("/student/resumes", headers=sh, files={"file": ("asha.docx", resume_docx_bytes(),
                                                                "application/vnd.openxmlformats-officedocument.wordprocessingml.document")}))
wait(lambda: c.get(f"/student/workflows/{up['workflow_run_id']}", headers=sh).json().get("status") == "completed", "resume processed")

emp = ok(c.post("/auth/register", json={"email": f"e2e.emp.{tag}@example.com", "password": PW, "full_name": "Acme HR",
                                        "account_type": "employer", "organization_name": f"Acme {tag}"}))
eh = {"Authorization": f"Bearer {emp['access_token']}"}
lever_id = str(uuid.uuid4())
jobs = {
    "greenhouse": ok(c.post("/employer/jobs", headers=eh, json={"title": "Backend Engineer", "description": JD_TEXT, "location": "Hyderabad",
                                                                "work_mode": "hybrid", "employment_type": "full_time",
                                                                "apply_url": f"{FIX}/gh/acme/jobs/1"})),
    "lever": ok(c.post("/employer/jobs", headers=eh, json={"title": "Data Engineer", "description": JD_TEXT, "location": "Hyderabad",
                                                           "work_mode": "hybrid", "employment_type": "full_time",
                                                           "apply_url": f"{FIX}/lever/acme/{lever_id}/apply"})),
}
for j in jobs.values():
    ok(c.post("/student/applications", headers=sh, json={"job_id": j["id"]}))


def apps_ready():
    a = c.get("/student/applications", headers=sh).json()
    return a if len(a) == 2 and all(x["approval_status"] == "pending" for x in a) else None


apps = {x["job"]["id"]: x for x in wait(apps_ready, "applications prepared")}
forms = {
    "greenhouse": {"ats": "greenhouse", "url": f"{FIX}/gh/acme/jobs/1",
                   "fields": apply_forms.parse_greenhouse(httpx.get(f"{FIX}/gh-api/acme/jobs/1").json()), "voluntary_sections": 1},
    "lever": {"ats": "lever", "url": f"{FIX}/lever/acme/{lever_id}/apply",
              "fields": apply_forms.parse_lever(httpx.get(f"{FIX}/lever/acme/{lever_id}/apply").text), "voluntary_sections": 0},
}


async def plan():
    async with SessionLocal() as db:
        for kind, j in jobs.items():
            app = await db.get(Application, uuid.UUID(apps[j["id"]]["id"]))
            student = await db.get(Student, app.student_id)
            user = await db.get(User, student.user_id)
            job = await db.get(Job, app.job_id)
            pd = profile_to_dict(await get_profile(db, student.id))
            app.answers = apply_forms.plan_answers(forms[kind], pd, student, job, app.cover_letter or "", ["Python", "SQL", "REST APIs"],
                                                   account_email=user.email)
            app.form_schema = {"ats": kind, "url": forms[kind]["url"], "fields": len(forms[kind]["fields"]),
                               "voluntary_sections": forms[kind]["voluntary_sections"], "fetched_at": "fixture"}
        await db.commit()


asyncio.run(plan())

# The student answers what only they can answer, then approves (exactly what the web app does).
MINE = {"question_104": "Yes", "question_105": "No", "question_106": "Hyderabad, India",
        "cards[abc-1][field0]": "6 LPA", "cards[abc-1][field1]": "Immediate"}
out = {"student_token": st["access_token"], "student_email": f"e2e.{tag}@example.com", "student_password": PW, "apps": {}}
for kind, j in jobs.items():
    aid = apps[j["id"]]["id"]
    path = f"/student/applications/{aid}"
    detail = ok(c.get(path, headers=sh))
    refused = c.post(f"{path}/approve", headers=sh)
    assert refused.status_code == 400, "approval must be refused while required questions are blank"
    answers = [{**a, "answer": MINE.get(a["key"], a["answer"])} for a in detail["answers"]]
    ok(c.patch(path, headers=sh, json={"answers": answers}))
    ok(c.post(f"{path}/approve", headers=sh))
    out["apps"][kind] = {"id": aid, "apply_url": j["apply_url"],
                         "planned": {a["key"]: {"answer": a["answer"], "source": a["source"]} for a in detail["answers"]}}
wait(lambda: all(ok(c.get(f"/student/applications/{a['id']}", headers=sh))["status"] == "prepared" for a in out["apps"].values()),
     "handoff after approval")
out["pairing_code"] = ok(c.post("/extension/pairing-code", headers=sh))["code"]
print(json.dumps(out))
