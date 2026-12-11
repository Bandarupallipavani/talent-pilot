"""Employer-form planning (Greenhouse / Lever) and the browser-extension API."""
import html
import json
from types import SimpleNamespace

import pytest

from app.services import apply_forms
from tests.conftest import register, run_workflows
from tests.fixtures import JD_TEXT
from tests.test_api import _student_with_resume

# Shape copied from the public Greenhouse Job Board API (?questions=true) for a real posting.
GH = {"questions": [
    {"label": "First Name", "required": True, "fields": [{"name": "first_name", "type": "input_text", "values": []}]},
    {"label": "Last Name", "required": True, "fields": [{"name": "last_name", "type": "input_text", "values": []}]},
    {"label": "Email", "required": True, "fields": [{"name": "email", "type": "input_text", "values": []}]},
    {"label": "Phone", "required": True, "fields": [{"name": "phone", "type": "input_text", "values": []}]},
    {"label": "Resume/CV", "required": False, "fields": [{"name": "resume", "type": "input_file", "values": []},
                                                        {"name": "resume_text", "type": "textarea", "values": []}]},
    {"label": "LinkedIn Profile", "required": False, "fields": [{"name": "question_101", "type": "input_text", "values": []}]},
    {"label": "Why do you want to join Acme?", "required": True, "fields": [{"name": "question_102", "type": "textarea", "values": []}]},
    {"label": "Pronouns", "required": False, "fields": [{"name": "question_103", "type": "multi_value_single_select",
                                                         "values": [{"label": "she/her"}, {"label": "he/him"}, {"label": "they/them"}]}]},
    {"label": "Are you authorized to work in the country for which you applied?", "required": True,
     "fields": [{"name": "question_104", "type": "multi_value_single_select", "values": [{"label": "Yes"}, {"label": "No"}]}]},
    {"label": "Have you ever worked for Acme before?", "required": True,
     "fields": [{"name": "question_105", "type": "multi_value_single_select", "values": [{"label": "Yes"}, {"label": "No"}]}]},
    {"label": "From where do you intend to work?", "required": True, "fields": [{"name": "question_106", "type": "input_text", "values": []}]},
]}

PD = {"full_name": "Asha Rao", "email": "asha@example.com", "phone": "+91 90000 00000", "links": {"linkedin": "https://linkedin.com/in/asha"},
      "projects": [{"name": "Library API", "technologies": ["Python", "FastAPI"]}], "preferred_titles": ["Backend Developer"],
      "experience": [], "education": [{"institution": "JNTU", "degree": "B.Tech", "end_year": 2026}], "total_experience_months": 3}
STUDENT = SimpleNamespace(linkedin_url=None, github_url=None, portfolio_url=None, phone=None, location="Hyderabad")
JOB = SimpleNamespace(title="Backend Engineer", company_name="Acme")


def _by_key(answers):
    return {a["key"]: a for a in answers}


def test_greenhouse_plan_fills_facts_and_never_guesses():
    form = {"fields": apply_forms.parse_greenhouse(GH)}
    a = _by_key(apply_forms.plan_answers(form, PD, STUDENT, JOB, "cover", ["Python", "REST APIs"]))
    assert "resume_text" not in a  # alternative input left to the form
    assert (a["first_name"]["answer"], a["last_name"]["answer"], a["email"]["answer"]) == ("Asha", "Rao", "asha@example.com")
    assert a["resume"]["source"] == "file"
    assert a["question_101"]["answer"] == "https://linkedin.com/in/asha"
    assert a["question_102"]["source"] == "drafted" and "Library API" in a["question_102"]["answer"]
    # legal / eligibility / intent questions are never answered by the agent
    for k in ("question_104", "question_105", "question_106"):
        assert a[k]["answer"] == "" and a[k]["source"] == "needs_you", k
    assert a["question_103"]["answer"] == "" and a["question_103"]["source"] == "optional"  # voluntary
    todo = apply_forms.unanswered_required(list(a.values()))
    assert len(todo) == 3 and all("Acme" in q or "authorized" in q or "intend" in q for q in todo)


def test_profile_value_must_match_a_select_option():
    form = {"fields": [{"key": "q", "question": "Current location", "type": "select", "required": True, "options": ["Pune", "Remote"]}]}
    a = apply_forms.plan_answers(form, PD, STUDENT, JOB, "", [])[0]
    assert a["answer"] == "" and a["source"] == "needs_you"  # "Hyderabad" isn't an option, so nothing is picked


def test_lever_cards_are_parsed_with_field_names():
    card = {"text": "About you", "fields": [
        {"type": "text", "text": "What is your Expected CTC?", "required": True},
        {"type": "multiple-choice", "text": "Notice period?", "required": True, "options": [{"text": "Immediate"}, {"text": "30 days"}]}]}
    page = ('<input type="text" data-qa="name-input" name="name" required><input name="email" type="email">'
            '<input class="application-file-input" name="resume" type="file"><textarea name="comments"></textarea>'
            f'<input type="hidden" value="{html.escape(json.dumps(card))}" name="cards[abc-1][baseTemplate]">')
    fields = {f["key"]: f for f in apply_forms.parse_lever(page)}
    assert {"name", "email", "resume", "comments", "cards[abc-1][field0]", "cards[abc-1][field1]"} <= set(fields)
    assert fields["cards[abc-1][field1]"]["type"] == "radio" and fields["cards[abc-1][field1]"]["options"] == ["Immediate", "30 days"]
    plan = _by_key(apply_forms.plan_answers({"fields": list(fields.values())}, PD, STUDENT, JOB, "My letter", []))
    assert plan["name"]["answer"] == "Asha Rao" and plan["comments"]["answer"] == "My letter"
    assert plan["cards[abc-1][field0]"]["source"] == "needs_you"  # salary expectations are the student's call


def test_detect_ats_from_urls():
    gh = SimpleNamespace(source_kind="greenhouse", external_id="figma:123", apply_url="https://boards.greenhouse.io/figma/jobs/123", url=None)
    lv = SimpleNamespace(source_kind="lever", external_id="x", apply_url="https://jobs.lever.co/paytm/6641f782-c6cd-483d-8a8a-b852b6445389/apply", url=None)
    other = SimpleNamespace(source_kind="employer", external_id="1", apply_url="https://careers.example.com/1", url=None)
    assert apply_forms.detect(gh)["board"] == "figma"
    assert apply_forms.detect(lv)["site"] == "paytm"
    assert apply_forms.detect(other) is None


# ------------------------------------------------------------------ API
async def _approved_application(c, monkeypatch, *, answer_required=True) -> tuple[dict, dict]:
    async def fake_form(job):
        return {"ats": "greenhouse", "url": "https://job-boards.greenhouse.io/acme/jobs/1", "fields": apply_forms.parse_greenhouse(GH),
                "voluntary_sections": 1, "fetched_at": "2026-12-04T00:00:00+00:00"}
    monkeypatch.setattr(apply_forms, "fetch_form", fake_form)
    emp = await register(c, "employer")
    job = (await c.post("/employer/jobs", headers=emp["headers"], json={
        "title": "Junior Python Developer", "description": JD_TEXT, "location": "Hyderabad", "work_mode": "hybrid",
        "employment_type": "full_time", "apply_url": "https://job-boards.greenhouse.io/acme/jobs/1"})).json()
    s = await _student_with_resume(c)
    await c.post("/student/applications", headers=s["headers"], json={"job_id": job["id"]})
    await run_workflows()
    app = (await c.get("/student/applications", headers=s["headers"])).json()[0]
    path = f"/student/applications/{app['id']}"
    detail = (await c.get(path, headers=s["headers"])).json()
    assert detail["form_schema"]["ats"] == "greenhouse"
    # approval is refused while the employer's required questions are unanswered
    r = await c.post(f"{path}/approve", headers=s["headers"])
    assert r.status_code == 400 and "authorized" in r.json()["detail"]
    if answer_required:
        answers = detail["answers"]
        for x in answers:
            if x["source"] == "needs_you":
                x["answer"] = "Yes" if x["options"] else "Hyderabad, India"
        edited = (await c.patch(path, headers=s["headers"], json={"answers": answers})).json()["answers"]
        assert {x["source"] for x in edited if x["key"] in ("question_104", "question_106")} == {"you"}
        assert all(x["required"] == y["required"] for x, y in zip(edited, detail["answers"], strict=True))
        assert (await c.post(f"{path}/approve", headers=s["headers"])).status_code == 200
        await run_workflows()
    return s, app


async def _pair(c, s) -> dict:
    code = (await c.post("/extension/pairing-code", headers=s["headers"])).json()["code"]
    r = await c.post("/extension/pair", json={"code": code})
    assert r.status_code == 200, r.text
    assert (await c.post("/extension/pair", json={"code": code})).status_code == 400  # single use
    return {"Authorization": f"Extension {r.json()['token']}"}


@pytest.mark.integration
async def test_extension_fills_only_approved_applications_and_records_real_confirmation(app_client, monkeypatch):
    c = app_client
    s, app = await _approved_application(c, monkeypatch)
    xh = await _pair(c, s)
    assert (await c.get("/extension/me", headers=xh)).json()["email"] == s["email"]
    assert (await c.get("/extension/me", headers=s["headers"])).status_code == 401  # session tokens don't work here
    ready = (await c.get("/extension/applications", headers=xh)).json()
    assert [x["id"] for x in ready] == [app["id"]] and ready[0]["ats"] == "greenhouse"
    pkg = (await c.get(f"/extension/applications/{app['id']}/package", headers=xh)).json()
    keys = {f["key"]: f for f in pkg["fields"]}
    assert keys["question_104"]["answer"] == "Yes" and keys["first_name"]["answer"]
    res = await c.get(f"/extension/applications/{app['id']}/files/resume", headers=xh)
    assert res.status_code == 200 and res.content[:5] == b"%PDF-"
    cl = await c.get(f"/extension/applications/{app['id']}/files/cover_letter", headers=xh)
    assert cl.status_code == 200 and cl.content[:5] == b"%PDF-"
    ev = f"/extension/applications/{app['id']}/events"
    assert (await c.post(ev, headers=xh, json={"type": "filled", "url": "https://job-boards.greenhouse.io/acme/jobs/1",
                                               "filled": 9, "needs_attention": ["Pronouns"], "captcha": True})).status_code == 200
    # a "confirmation" on some other site is rejected
    bad = await c.post(ev, headers=xh, json={"type": "submitted", "url": "https://evil.example.com/thanks"})
    assert bad.status_code == 400
    ok = await c.post(ev, headers=xh, json={"type": "submitted", "url": "https://job-boards.greenhouse.io/acme/jobs/1/confirmation"})
    assert ok.status_code == 200 and ok.json()["status"] == "applied"
    detail = (await c.get(f"/student/applications/{app['id']}", headers=s["headers"])).json()
    assert detail["submission_method"] == "extension_assisted" and "confirmation" in detail["confirmation_ref"]
    assert any("filled 9" in (h["note"] or "") for h in detail["history"])
    # once submitted, the extension can't fetch or re-submit it
    assert (await c.get(f"/extension/applications/{app['id']}/package", headers=xh)).status_code == 409
    assert (await c.get("/extension/applications", headers=xh)).json() == []


@pytest.mark.integration
async def test_extension_access_is_scoped_and_revocable(app_client, monkeypatch):
    c = app_client
    s, app = await _approved_application(c, monkeypatch, answer_required=False)  # still pending approval
    xh = await _pair(c, s)
    assert (await c.get(f"/extension/applications/{app['id']}/package", headers=xh)).status_code == 403
    other = await register(c)
    oh = await _pair(c, other)
    assert (await c.get(f"/extension/applications/{app['id']}/package", headers=oh)).status_code == 404
    assert (await c.post("/extension/pair", json={"code": "ABCD-EFGH"})).status_code == 400
    conns = (await c.get("/extension/connections", headers=s["headers"])).json()
    assert len(conns) == 1
    assert (await c.delete(f"/extension/connections/{conns[0]['id']}", headers=other["headers"])).status_code == 404
    assert (await c.delete(f"/extension/connections/{conns[0]['id']}", headers=s["headers"])).status_code == 200
    assert (await c.get("/extension/me", headers=xh)).status_code == 401
