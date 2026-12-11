"""Read an employer's real application form and plan truthful answers for it.

Supported ATS forms:
  greenhouse — fields come from the public Job Board API (``?questions=true``), the same field names the hosted form uses.
  lever      — standard fields plus custom "cards", read from the public apply page.

The planner only fills what the candidate's own profile substantiates, drafts free-text answers from profile facts (marked
for review), and leaves everything else for the student: work authorisation, sponsorship, salary, notice period,
previous employment, legal acknowledgements and all voluntary demographic questions are never guessed.
"""
from __future__ import annotations

import html as htmllib
import json
import logging
import re
from datetime import UTC, datetime
from urllib.parse import urlparse

import httpx

log = logging.getLogger("talentpilot.apply_forms")

GREENHOUSE_HOSTS = ("boards.greenhouse.io", "job-boards.greenhouse.io", "job-boards.eu.greenhouse.io", "boards.eu.greenhouse.io")
LEVER_HOSTS = ("jobs.lever.co", "jobs.eu.lever.co")
UA = "TalentPilot/1.0 (+application form reader)"

# Questions the agent must never answer on the student's behalf.
SENSITIVE = re.compile(
    r"authori[sz]|sponsor|visa|citizen|work permit|legally|right to work|previously (work|employ)|ever (work|been employ)"
    r"|worked (for|at|with) .{0,40}before|relative|related to|non-?compete|criminal|convict|background (check|verification)"
    r"|salary|compensation|\bctc\b|\bpay\b|notice period|start date|available to start|availability|joining|relocat"
    r"|intend to work|willing to|gender|\brace\b|ethnic|veteran|disab|pronoun|sexual|orientation|\bage\b|date of birth"
    r"|hispanic|latino|how did you (hear|find)|referr|consent|privacy|acknowledg|\bagree|certify|terms|policy|signature", re.I)
WHY = re.compile(r"\bwhy\b.*\b(join|interest|apply|role|us|company|position|want)|what (excites|interests|attracts|draws) you"
                 r"|motivat|cover letter", re.I)


def detect(job) -> dict | None:
    """Which ATS hosts this job's form, and its identifiers."""
    url = job.apply_url or job.url or ""
    u = urlparse(url)
    host = (u.hostname or "").lower()
    if job.source_kind == "greenhouse" and ":" in (job.external_id or ""):
        board, jid = job.external_id.split(":", 1)
        return {"ats": "greenhouse", "board": board, "job_id": jid, "url": url}
    if host in GREENHOUSE_HOSTS:
        m = re.match(r"/([^/]+)/jobs/(\d+)", u.path)
        if m:
            return {"ats": "greenhouse", "board": m.group(1), "job_id": m.group(2), "url": url}
    if host in LEVER_HOSTS:
        m = re.match(r"/([^/]+)/([0-9a-f-]{36})", u.path)
        if m:
            return {"ats": "lever", "site": m.group(1), "posting_id": m.group(2),
                    "url": f"https://{host}/{m.group(1)}/{m.group(2)}/apply"}
    return None


_GH_TYPES = {"input_text": "text", "textarea": "textarea", "input_file": "file",
             "multi_value_single_select": "select", "multi_value_multi_select": "multiselect"}


def parse_greenhouse(data: dict) -> list[dict]:
    fields = []
    for q in data.get("questions", []):
        for f in q.get("fields", []):
            t = _GH_TYPES.get(f.get("type"))
            # Alternative inputs for the same question (pasting resume text instead of a file) are left to the form.
            if not t or f["name"] in ("resume_text", "cover_letter_text"):
                continue
            fields.append({"key": f["name"], "question": (q.get("label") or f["name"]).strip(), "type": t,
                           "required": bool(q.get("required")), "options": [v["label"] for v in f.get("values", [])]})
    return fields


_LEVER_STD = [("name", "Full name", "text", True), ("email", "Email", "text", True), ("phone", "Phone", "text", False),
              ("location", "Current location", "text", False), ("org", "Current company", "text", False),
              ("urls[LinkedIn]", "LinkedIn URL", "text", False), ("urls[Github]", "GitHub URL", "text", False),
              ("urls[Portfolio]", "Portfolio URL", "text", False), ("urls[Other]", "Other website", "text", False),
              ("resume", "Resume/CV", "file", True), ("comments", "Additional information", "textarea", False)]
_LEVER_CARD_TYPES = {"text": "text", "textarea": "textarea", "multiple-choice": "radio", "multiple-select": "checkbox",
                     "dropdown": "select"}


def parse_lever(page: str) -> list[dict]:
    fields = []
    for key, label, t, req in _LEVER_STD:
        m = re.search(r'<(?:input|textarea)[^>]*name="' + re.escape(key) + r'"[^>]*>', page)
        if m:
            fields.append({"key": key, "question": label, "type": t, "required": req or "required" in m.group(0), "options": []})
    for m in re.finditer(r'<input type="hidden" value="([^"]*)"[^>]*name="cards\[([^\]]+)\]\[baseTemplate\]"', page):
        try:
            card = json.loads(htmllib.unescape(m.group(1)))
        except ValueError:
            continue
        for i, f in enumerate(card.get("fields", [])):
            t = _LEVER_CARD_TYPES.get(f.get("type"))
            if not t:
                continue
            fields.append({"key": f"cards[{m.group(2)}][field{i}]", "question": (f.get("text") or "").strip(), "type": t,
                           "required": bool(f.get("required")), "options": [o.get("text", "") for o in f.get("options", [])]})
    return fields


async def fetch_form(job) -> dict | None:
    """Read the live form. Returns None when the ATS is unsupported or unreachable (the student then fills it unaided)."""
    d = detect(job)
    if not d:
        return None
    try:
        async with httpx.AsyncClient(timeout=20, headers={"User-Agent": UA}, follow_redirects=True) as c:
            if d["ats"] == "greenhouse":
                r = await c.get(f"https://boards-api.greenhouse.io/v1/boards/{d['board']}/jobs/{d['job_id']}",
                                params={"questions": "true"})
                r.raise_for_status()
                data = r.json()
                fields = parse_greenhouse(data)
                voluntary = len(data.get("demographic_questions") or []) + len(data.get("compliance") or [])
            else:
                r = await c.get(d["url"])
                r.raise_for_status()
                fields = parse_lever(r.text)
                voluntary = 1 if "surveysResponses[" in r.text or "eeo[" in r.text else 0
    except (httpx.HTTPError, ValueError) as e:
        log.info("form fetch failed for %s: %s", d.get("url"), e)
        return None
    if not fields:
        return None
    return {"ats": d["ats"], "url": d["url"], "fields": fields, "voluntary_sections": voluntary,
            "fetched_at": datetime.now(UTC).isoformat()}


# ------------------------------------------------------------------ answer planning
def _current_job(pd: dict) -> dict | None:
    return next((e for e in pd.get("experience", []) if e.get("is_current") or not e.get("end")), None)


def _links(pd: dict, student) -> dict:
    links = {k.lower(): v for k, v in (pd.get("links") or {}).items() if v}
    return {"linkedin": student.linkedin_url or links.get("linkedin"), "github": student.github_url or links.get("github"),
            "portfolio": student.portfolio_url or links.get("portfolio") or links.get("website")}


def draft_why(pd: dict, job, matched: list[str]) -> str:
    """A short, editable motivation answer built only from profile facts and the job's own requirements."""
    skills = matched[:3]
    proj = next((p for p in pd.get("projects", []) if p.get("name")), None)
    parts = [f"The {job.title} role at {job.company_name} matches the work I want to do"
             + (f": it centres on {', '.join(skills[:-1]) + ' and ' + skills[-1] if len(skills) > 1 else skills[0]}, which I have used hands-on"
                if skills else "") + "."]
    if proj:
        parts.append(f"For example, I built {proj['name']}" + (f" with {', '.join(proj['technologies'][:3])}" if proj.get("technologies") else "") + ".")
    title = (pd.get("preferred_titles") or [None])[0]
    if title:
        parts.append(f"I want to keep growing as a {title}, and this team is a strong place to do that.")
    return " ".join(parts)


def _fit_option(value: str | None, options: list[str]) -> str | None:
    if not value:
        return None
    if not options:
        return value
    return next((o for o in options if o.strip().lower() == value.strip().lower()), None)


def plan_answers(form: dict, pd: dict, student, job, cover_letter: str, matched: list[str], account_email: str | None = None) -> list[dict]:
    first, _, last = (pd.get("full_name") or "").strip().partition(" ")
    links = _links(pd, student)
    cur = _current_job(pd)
    edu = next((e for e in pd.get("education", []) if e.get("institution")), None)
    out = []
    for f in form["fields"]:
        key, label, t = f["key"], f["question"], f["type"]
        low = label.lower()
        value, source, note = None, None, None
        if t == "file":
            if key in ("resume",) or "resume" in low or re.search(r"\bcv\b", low):
                value, source = "Tailored resume (PDF)", "file"
            elif "cover" in low:
                value, source = "Cover letter (PDF)", "file"
        elif key == "first_name":
            value, source = first, "profile"
        elif key == "last_name":
            value, source = last, "profile"
        elif key == "name" or low in ("full name", "name"):
            value, source = pd.get("full_name"), "profile"
        elif key == "email" or "email" in low:
            value, source = pd.get("email") or account_email, "profile"
        elif key == "phone" or re.search(r"\bphone|mobile\b", low):
            value, source = student.phone or pd.get("phone"), "profile"
        elif SENSITIVE.search(label):
            source = "needs_you"
            note = "Only you can answer this — the agent never guesses it."
        elif "linkedin" in low:
            value, source = links["linkedin"], "profile"
        elif "github" in low:
            value, source = links["github"], "profile"
        elif re.search(r"portfolio|website|personal (site|page)|blog", low):
            value, source = links["portfolio"], "profile"
        elif key == "org" or re.search(r"current (company|employer|organi[sz]ation)", low):
            value, source = (cur or {}).get("company"), "profile"
        elif re.search(r"current (title|role|position|designation)", low):
            value, source = (cur or {}).get("title"), "profile"
        elif re.search(r"\b(current )?location\b|which city|where are you (based|located)", low):
            value, source = student.location or pd.get("location"), "profile"
        elif re.search(r"universit|college|school|institution", low) and edu:
            value, source = edu.get("institution"), "profile"
        elif re.search(r"\bdegree\b|qualification", low) and edu:
            value, source = edu.get("degree"), "profile"
        elif re.search(r"graduat", low) and edu and edu.get("end_year"):
            value, source = str(edu["end_year"]), "profile"
        elif re.search(r"years of (relevant |professional )?experience", low) and pd.get("total_experience_months") is not None:
            value, source = str(round((pd["total_experience_months"] or 0) / 12, 1)).rstrip("0").rstrip("."), "profile"
            note = "Calculated from the experience on your resume."
        elif WHY.search(label) and t in ("text", "textarea"):
            value, source = draft_why(pd, job, matched), "drafted"
            note = "Drafted from your profile — make it personal before approving."
        elif key == "comments":
            value, source = cover_letter, "drafted"
            note = "Your cover letter, pasted as additional information."
        if t in ("select", "radio", "multiselect", "checkbox") and source == "profile":
            fitted = _fit_option(value, f["options"])
            if fitted is None:
                value, source, note = None, None, None
            else:
                value = fitted
        if source in (None, "profile") and not value:
            # Nothing substantiated to put here: required questions go to the student, optional ones stay blank.
            source = "needs_you" if f["required"] else "optional"
            note = note or (None if f["required"] else "Optional — leave blank or add your own answer.")
        if source == "needs_you" and not f["required"]:
            source, note = "optional", "Optional — the agent leaves this for you to decide."
        out.append({"key": key, "question": label, "type": t, "required": f["required"], "options": f["options"],
                    "answer": value or "", "source": source, "note": note})
    return out


def unanswered_required(answers: list[dict]) -> list[str]:
    return [a["question"] for a in answers
            if a.get("required") and a.get("type") != "file" and not str(a.get("answer") or "").strip()]
