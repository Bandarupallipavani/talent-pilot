"""LinkedIn connections import, the Referral agent, GitHub analysis + Learning agent, and InterviewForge SSO."""
import jwt
import pytest

from app.agents import learning as learning_agent
from app.agents.referral import draft_message, rank_contact
from app.services import github, linkedin
from app.services.learning_catalog import TRACKS
from tests.conftest import register, run_workflows
from tests.fixtures import JD_TEXT
from tests.test_extension import _student_with_resume

# The shape of LinkedIn's real export: a notes preamble, then the header row.
EXPORT = (
    "﻿Notes:\n"
    "\"When exporting your connection data, you may notice that some of the email addresses are missing.\"\n"
    "\n"
    "First Name,Last Name,URL,Email Address,Company,Position,Connected On\n"
    "Priya,Sharma,https://www.linkedin.com/in/priya-sharma-dev,,Acme Robotics Pvt Ltd,Senior Software Engineer,12 Mar 2025\n"
    "Rahul,Verma,https://www.linkedin.com/in/rahulverma,rahul@example.com,Acme Robotics,Talent Acquisition Partner,01 Jan 2024\n"
    "Neha,Iyer,https://evil.example.com/in/neha,,Globex,Product Designer,05 Feb 2023\n"
    "Priya,Sharma,https://www.linkedin.com/in/priya-sharma-dev,,Acme Robotics Pvt Ltd,Senior Software Engineer,12 Mar 2025\n"
    ",,,,,,\n"
)


# ------------------------------------------------------------------ unit
def test_connections_export_is_parsed_safely():
    contacts, skipped = linkedin.parse_connections_csv(EXPORT.encode())
    assert [c.full_name for c in contacts] == ["Priya Sharma", "Rahul Verma", "Neha Iyer"]
    assert skipped == 2  # the duplicate row and the empty row
    assert contacts[0].connected_on.isoformat() == "2025-03-12"
    assert contacts[1].email == "rahul@example.com" and contacts[0].email is None
    assert contacts[2].profile_url is None  # only linkedin.com links are kept
    with pytest.raises(ValueError):
        linkedin.parse_connections_csv(b"just,some,csv\n1,2,3\n")


def test_company_matching_ignores_suffixes_but_not_lookalikes():
    assert linkedin.same_company("Acme Robotics Pvt Ltd", "Acme Robotics")
    assert linkedin.same_company("Google India Private Limited", "Google")
    assert linkedin.same_company("Amazon Web Services", "Amazon")
    assert not linkedin.same_company("Meta", "Metaverse Labs")
    assert not linkedin.same_company("Acme", "Globex")


def test_contacts_are_ranked_with_reasons():
    eng, eng_why = rank_contact("Senior Software Engineer", "Junior Python Developer")
    rec, rec_why = rank_contact("Talent Acquisition Partner", "Junior Python Developer")
    other, _ = rank_contact("Office Administrator", "Junior Python Developer")
    assert eng > rec > other
    assert any("similar area" in r for r in eng_why) and any("recruiting" in r for r in rec_why)


def test_referral_message_states_only_profile_facts():
    subject, body = draft_message(channel="email", contact_name="Priya Sharma", relationship=None, student_name="Aarav Rao",
                                  headline="Final-year B.Tech CSE student", skills=["Python", "SQL"], job_title="Junior Python Developer",
                                  company="Acme Robotics", job_url="https://acme.example/jobs/1",
                                  student_links={"linkedin": "https://www.linkedin.com/in/aarav"})
    assert subject == "Referral request: Junior Python Developer at Acme Robotics"
    assert body.startswith("Hi Priya,") and "Python and SQL" in body and "https://acme.example/jobs/1" in body
    assert "Final-year B.Tech CSE student" in body and body.rstrip().endswith("https://www.linkedin.com/in/aarav")
    _, li = draft_message(channel="linkedin", contact_name="Priya", relationship="college senior", student_name="Aarav Rao",
                          headline=None, skills=[], job_title="SDE", company="Acme", job_url=None)
    assert "college senior" in li and "worked with" not in li and li.rstrip().endswith("Aarav")
    _, fu = draft_message(channel="linkedin", contact_name="Priya", relationship=None, student_name="Aarav Rao", headline=None,
                          skills=[], job_title="SDE", company="Acme", job_url=None, follow_up=True)
    assert "following up" in fu


def test_repository_tree_signals_carry_evidence():
    paths = ["services/orders/Dockerfile", "services/payments/Dockerfile", "services/orders/src/domain/order.py",
             "services/orders/src/adapters/postgres.py", ".github/workflows/ci.yml", "tests/test_orders.py",
             "app/controllers/orders.py", "app/services/billing.py", "infra/main.tf", "src/events/order_placed.py"]
    s = github.scan_tree(paths)
    assert s["microservices"].startswith("2 services")
    assert s["hexagonal"] == "services/orders/src/adapters/postgres.py"
    assert s["ci"] == ".github/workflows/ci.yml" and s["testing"] == "tests/test_orders.py"
    assert s["layered"] == "app/controllers/orders.py + app/services/billing.py"
    assert s["iac"] == "infra/main.tf" and s["event_driven"] == "src/events/order_placed.py"
    assert github.scan_tree(["README.md", "main.py"]) == {}
    assert "cqrs" not in github.scan_tree(["app/management/commands/seed.py"])  # Django CLI commands aren't CQRS
    assert github.scan_tree(["src/commands/place_order.ts", "src/queries/order_summary.ts"])["cqrs"].startswith("src/commands/")


def test_manifest_dependencies_are_parsed():
    assert {"react", "kafkajs"} <= github._deps("web/package.json", '{"dependencies": {"react": "19"}, "devDependencies": {"kafkajs": "2"}}')
    assert {"fastapi", "celery", "pytest"} <= github._deps("requirements.txt", "fastapi>=0.1\n# c\ncelery[redis]==5\n-r dev.txt\npytest\n")
    assert "django" in github._deps("pyproject.toml", '[project]\ndependencies = ["Django>=5", "redis"]\n')
    assert "github.com/gin-gonic/gin" in github._deps("go.mod", "module x\n\nrequire (\n\tgithub.com/gin-gonic/gin v1.10.0\n)\n")
    assert github._compose_services("services:\n  api:\n    image: a\n  db:\n    image: b\n  redis:\n    image: c\nvolumes: {}\n") == 3


def test_learning_path_prefers_demanded_tracks_the_student_has_not_practised():
    from collections import Counter

    analysis = {"signals": {"testing": [{"repo": "shop", "url": "u", "evidence": "tests/test_a.py"}]},
                "languages": [{"name": "Python", "share": 80.0}], "frameworks": {"FastAPI": ["shop"]}}
    path = learning_agent.build_path(TRACKS, analysis, {"docker"}, Counter({"microservices": 30, "event_driven": 20, "testing": 30}), 40)
    by = {t["key"]: t for t in path}
    assert by["testing"]["status"] == "practiced" and by["testing"]["evidence"][0]["evidence"] == "tests/test_a.py"
    assert by["delivery"]["status"] == "on_resume" and by["microservices"]["status"] == "new"
    assert path[0]["key"] == "microservices" and by["microservices"]["suggested_stack"] == "FastAPI"
    assert by["microservices"]["priority"] > by["testing"]["priority"]


def test_markup_and_style_languages_are_never_suggested_as_a_stack():
    from collections import Counter

    analysis = {"signals": {}, "frameworks": {}, "languages": [{"name": "CSS", "share": 70.0}, {"name": "HTML", "share": 20.0},
                                                                 {"name": "Go", "share": 10.0}]}
    assert learning_agent.primary_language(analysis) == "Go"
    assert learning_agent.build_path(TRACKS, analysis, set(), Counter(), 0)[0]["suggested_stack"] == "Go"
    only_markup = {"signals": {}, "frameworks": {}, "languages": [{"name": "CSS", "share": 100.0}]}
    assert learning_agent.primary_language(only_markup) is None


# ------------------------------------------------------------------ API
async def _job(c, company="Acme Robotics"):
    emp = await register(c, "employer", org=company)
    return (await c.post("/employer/jobs", headers=emp["headers"], json={
        "title": "Junior Python Developer", "description": JD_TEXT, "location": "Hyderabad", "work_mode": "hybrid",
        "employment_type": "full_time", "apply_url": "https://acme.example/jobs/1"})).json()


@pytest.mark.integration
async def test_referral_flow_needs_approval_and_the_student_sends_on_linkedin(app_client):
    c = app_client
    s = await _student_with_resume(c)
    h = s["headers"]
    job = await _job(c)
    await run_workflows()

    r = await c.post("/network/import", headers=h, files={"file": ("Connections.csv", EXPORT.encode(), "text/csv")})
    assert r.status_code == 200 and r.json() == {"added": 3, "updated": 0, "skipped": 2, "total": 3}
    again = (await c.post("/network/import", headers=h, files={"file": ("c.csv", EXPORT.replace("Senior Software Engineer", "Staff Engineer").encode(), "text/csv")})).json()
    assert again["added"] == 0 and again["updated"] == 1  # a re-import refreshes job changes instead of duplicating

    sug = (await c.post("/referrals/suggest", headers=h, json={"job_id": job["id"]})).json()
    assert [x["name"] for x in sug["suggestions"]] == ["Priya Sharma", "Rahul Verma"]  # Neha works elsewhere
    priya, rahul = sug["suggestions"]
    assert rahul["has_email"] and not priya["has_email"]

    # email needs an address; LinkedIn needs the student to send it
    assert (await c.post("/referrals", headers=h, json={"job_id": job["id"], "contact_id": priya["contact_id"], "channel": "email"})).status_code == 400
    req = (await c.post("/referrals", headers=h, json={"job_id": job["id"], "contact_id": priya["contact_id"]})).json()
    assert req["status"] == "draft" and req["message"].startswith("Hi Priya,") and req["job"]["company"] == "Acme Robotics"
    rid = req["id"]
    assert (await c.post(f"/referrals/{rid}/status", headers=h, json={"status": "sent"})).status_code == 400  # not approved yet
    edited = (await c.patch(f"/referrals/{rid}", headers=h, json={"message": req["message"] + "\n\nP.S. We met at the hackathon."})).json()
    assert edited["status"] == "draft" and "hackathon" in edited["message"]

    ok = (await c.post(f"/referrals/{rid}/approve", headers=h)).json()
    assert ok["next"] == "send_on_linkedin" and ok["profile_url"] == "https://www.linkedin.com/in/priya-sharma-dev"
    assert (await c.post(f"/referrals/{rid}/follow-up", headers=h)).status_code == 400  # not sent yet
    sent = (await c.post(f"/referrals/{rid}/status", headers=h, json={"status": "sent"})).json()
    assert sent["status"] == "sent" and sent["sent_at"]
    fu = (await c.post(f"/referrals/{rid}/follow-up", headers=h)).json()
    assert fu["status"] == "draft" and "following up" in fu["message"] and fu["follow_ups"] == 1
    assert [e["event"] for e in fu["history"]] == ["drafted", "edited", "approved", "sent", "follow_up_drafted"]

    # email channel without SMTP or Gmail send access is refused and stays a draft
    em = (await c.post("/referrals", headers=h, json={"job_id": job["id"], "contact_id": rahul["contact_id"], "channel": "email"})).json()
    r = await c.post(f"/referrals/{em['id']}/approve", headers=h)
    assert r.status_code == 400 and "isn't set up" in r.json()["detail"]
    assert next(x for x in (await c.get("/referrals", headers=h)).json() if x["id"] == em["id"])["status"] == "draft"

    opp = (await c.get("/referrals/opportunities", headers=h)).json()
    assert opp["network_imported"] is True

    # another student can't see or touch any of it
    other = await register(c, "student")
    assert (await c.get(f"/referrals/{rid}", headers=other["headers"])).status_code in (404, 405)
    assert (await c.post(f"/referrals/{rid}/approve", headers=other["headers"])).status_code == 404
    assert (await c.get("/network/contacts", headers=other["headers"])).json()["total"] == 0

    # do-not-contact blocks drafting; deleting the network removes its requests too
    await c.patch(f"/network/contacts/{rahul['contact_id']}", headers=h, json={"do_not_contact": True})
    assert (await c.post("/referrals", headers=h, json={"job_id": job["id"], "contact_id": rahul["contact_id"]})).status_code == 400
    assert (await c.delete("/network/contacts", headers=h)).json()["deleted"] == 3
    assert (await c.get("/referrals", headers=h)).json() == []


@pytest.mark.integration
async def test_github_analysis_feeds_the_learning_path(app_client, monkeypatch):
    c = app_client
    s = await _student_with_resume(c)
    h = s["headers"]

    async def fake_get(self, path, **params):
        return {"id": 4242, "login": "aarav-dev", "name": "Aarav", "avatar_url": None, "html_url": "https://github.com/aarav-dev"} \
            if path == "/users/aarav-dev" else None

    async def fake_analyze(login, token=None):
        assert login == "aarav-dev" and token is None
        return {"login": login, "analyzed_at": "2026-12-04T00:00:00+00:00", "repos_listed": 3, "repos_scanned": 3, "api_calls": 9,
                "languages": [{"name": "Python", "share": 90.0}], "frameworks": {"FastAPI": ["shop-api"]},
                "signals": {"messaging": [{"repo": "shop-api", "url": "https://github.com/aarav-dev/shop-api", "evidence": "requirements.txt: celery"}]},
                "repos": []}

    monkeypatch.setattr(github.Client, "get", fake_get)
    monkeypatch.setattr(github, "analyze", fake_analyze)

    conns = (await c.get("/connections", headers=h)).json()
    assert conns["github"]["account"] is None and conns["linkedin"]["configured"] is False
    assert (await c.get("/connections/linkedin/start", headers=h)).status_code == 503  # honest "not configured"
    assert (await c.post("/connections/github/username", headers=h, json={"login": "no such user!"})).status_code == 422
    linked = (await c.post("/connections/github/username", headers=h, json={"login": "aarav-dev"})).json()
    assert linked["account"]["verified"] is False and linked["account"]["username"] == "aarav-dev"
    assert "completed" in await run_workflows()

    page = (await c.get("/learning", headers=h)).json()
    assert page["github"]["login"] == "aarav-dev" and page["github"]["frameworks"] == {"FastAPI": ["shop-api"]}
    ev = next(t for t in page["tracks"] if t["key"] == "event_driven")
    assert ev["status"] == "practiced" and ev["evidence"][0]["evidence"] == "requirements.txt: celery"
    assert all("access_token" not in str(v) for v in conns.values())
    assert (await c.get("/learning/tracks/nope/examples", headers=h)).status_code == 404

    assert (await c.delete("/connections/github", headers=h)).json() == {"ok": True}
    assert (await c.get("/learning", headers=h)).json()["github"] is None


@pytest.mark.integration
async def test_forge_sso_tokens_are_short_lived_and_scoped(app_client, monkeypatch):
    from app.core.config import settings

    c = app_client
    s = await register(c, "student")
    monkeypatch.setattr(settings, "forge_sso_secret", "")
    assert (await c.post("/forge/sso", headers=s["headers"])).status_code == 503
    monkeypatch.setattr(settings, "forge_sso_secret", "t" * 48)
    tok = (await c.post("/forge/sso", headers=s["headers"])).json()["token"]
    claims = jwt.decode(tok, "t" * 48, algorithms=["HS256"], audience="interviewforge")
    assert claims["email"] == s["email"] and claims["exp"] - claims["iat"] == 60 and claims["jti"]
    emp = await register(c, "employer")
    assert (await c.post("/forge/sso", headers=emp["headers"])).status_code == 403  # students only


async def test_admin_health_reports_the_practice_area_from_a_live_probe(monkeypatch):
    from app.api.routes.admin import _forge_health
    from app.core.config import settings

    monkeypatch.setattr(settings, "forge_sso_secret", "")
    assert (await _forge_health()).startswith("not_configured")
    monkeypatch.setattr(settings, "forge_sso_secret", "x" * 48)
    monkeypatch.setattr(settings, "forge_url", "http://127.0.0.1:9")  # nothing listens on the discard port
    assert (await _forge_health()).startswith("unreachable")
