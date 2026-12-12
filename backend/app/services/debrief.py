"""Rejection debriefs: the most likely reasons an application was turned down, and a plan to fix them.

Employers rarely say why, so this is an estimate built from what the platform knows: the match against the posting
(mandatory gaps, missing skills, experience), the ATS estimate of the resume that was sent, how far the application
got, how much the student practised, what the company usually asks (its playbook), and anything the employer did say.
Every reason lists its evidence and a confidence, and nothing here is shown to anyone but the student.
"""
import re
from collections import Counter

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

VERSION = 1
DISCLAIMER = ("Employers rarely share their reasons, so these are likely causes worked out from your match, resume and "
              "progress. Treat them as leads to check, not as the employer's decision.")
STAGE_LABELS = {"screening": "Rejected at resume screening", "assessment": "Rejected after a test or shortlist",
                "interview": "Rejected after interviews", "final": "Rejected at the final stage"}
_TEST_ROUND = re.compile(r"\b(test|assessment|aptitude|online round|oa|hackerrank|hackerearth|codility|quiz)\b", re.I)
_EMPLOYER = [
    ("role_closed", re.compile(r"(position|role|opening|requirement)s? (has|have|was|were|is) (been )?(filled|closed|put on hold|on hold)|hiring freeze|headcount|no longer (hiring|available)", re.I)),
    ("academic", re.compile(r"\b(cgpa|gpa|percentage|backlogs?|eligibility criteria|academic criteria|cut-?off)\b", re.I)),
    ("experience", re.compile(r"\b(more|enough|sufficient|relevant|prior) (years of )?experience\b|experienced candidates?|years of experience", re.I)),
    ("communication", re.compile(r"\b(communication|english|articulat\w+|spoken|fluency|presentation skills)\b", re.I)),
    ("technical", re.compile(r"\b(technical|coding|problem[- ]solving|data structures|algorithms?|dsa|programming) (skills?|round|assessment|depth|knowledge)?", re.I)),
    ("fit", re.compile(r"\b(culture|cultural|team) fit\b|better (fit|match|aligned)|closer match|more closely (match|aligned)", re.I)),
    ("logistics", re.compile(r"\b(location|relocat\w+|notice period|salary expectations?|ctc expectations?|compensation|joining date|availability)\b", re.I)),
]
EMPLOYER_TITLES = {
    "role_closed": "The role was closed or filled",
    "academic": "Academic cut-offs",
    "experience": "Not enough relevant experience",
    "communication": "Communication",
    "technical": "Technical depth",
    "fit": "Team or role fit",
    "logistics": "Location, notice period or salary",
}


def stage_of(statuses: list[str], interviews: list[dict]) -> str:
    s = set(statuses)
    if s & {"selected", "offer_received"}:
        return "final"
    if interviews or "interview_scheduled" in s:
        names = [f"{i.get('round_name') or ''} {i.get('title') or ''}" for i in interviews]
        return "assessment" if names and all(_TEST_ROUND.search(n) for n in names) else "interview"
    if "shortlisted" in s:
        return "assessment"
    return "screening"


def employer_codes(text: str | None) -> list[str]:
    return [code for code, rx in _EMPLOYER if text and rx.search(text)]


def _reason(code, title, detail, confidence, evidence=None) -> dict:
    return {"code": code, "title": title, "detail": detail, "confidence": confidence, "evidence": [e for e in (evidence or []) if e]}


def _plan(code, title, detail, link, action) -> dict:
    return {"code": code, "title": title, "detail": detail, "link": link, "action": action}


def analyze(f: dict) -> dict:
    """f: job, match, ats, tailored, statuses, interviews, submitted_at, prep_scores, playbook_topics, student_skills,
    experience_months, employer_reason, skill_demand ({skill: matches needing it}), email_id."""
    job, m, ats = f["job"], f.get("match") or {}, f.get("ats")
    stage = stage_of(f.get("statuses", []), f.get("interviews", []))
    reasons: list[dict] = []
    plan: list[dict] = []
    jid = job["id"]
    said = employer_codes(f.get("employer_reason"))

    # What the employer said outranks every inference.
    for code in said:
        detail = {"role_closed": "This usually isn't about you. Keep the company on your list and watch for it to reopen.",
                  }.get(code, "From what the employer told you.")
        reasons.append(_reason(f"employer_{code}", EMPLOYER_TITLES[code], detail, "high", [f.get("employer_reason", "")[:300]]))

    gaps = m.get("mandatory_gaps") or []
    missing = m.get("missing_required") or []
    req_total = len(missing) + len([s for s in (m.get("matched_skills") or []) if s])
    if gaps:
        reasons.append(_reason("mandatory_gap", "You didn't meet a stated requirement",
                               "Screening often filters on hard requirements before anyone reads the resume.", "high", gaps[:5]))
        plan.append(_plan("eligible_only", "Apply where you meet every requirement",
                          "Filter your matches to roles with no mandatory gaps, so your applications reach a person.",
                          "/student/matches", "Show eligible matches"))
        if any(re.search(r"cgpa|marks|backlog|batch|branch|gap", g, re.I) for g in gaps):
            plan.append(_plan("academics", "Keep your academic details current",
                              "Cut-offs are checked against your saved CGPA, marks, backlogs and batch.", "/student/profile", "Update details"))
    if missing:
        share = len(missing) / max(req_total, 1)
        conf = "high" if share >= 0.5 and stage == "screening" else "medium" if share >= 0.25 or stage == "screening" else "low"
        reasons.append(_reason("missing_skills", f"Missing {len(missing)} required skill{'s' if len(missing) > 1 else ''}",
                               "The posting lists these as required and your profile doesn't show them.", conf, missing[:8]))
        demand = f.get("skill_demand") or {}
        top = sorted(missing, key=lambda s: -demand.get(s, 0))[:3]
        for s in top:
            n = demand.get(s, 0)
            plan.append(_plan(f"learn:{s}", f"Learn {s}" + (f": {n} of your other matches ask for it" if n > 1 else ""),
                              "Build something small with it and add it to your profile only once it's real.", "/student/learning", "Plan it"))
    if ats:
        kw_have = (ats.get("missing_supported") or [])[:8]
        if ats.get("overall") is not None and ats["overall"] < 60:
            reasons.append(_reason("ats_low", f"Resume scored {round(ats['overall'])}/100 for this posting",
                                   "An ATS or a recruiter skimming for keywords may have passed over it.",
                                   "medium" if stage == "screening" else "low",
                                   [f"Keyword match {round(ats.get('keywords') or 0)}/100"] + [f"Formatting: {x}" for x in (ats.get("formatting_issues") or [])[:2]]))
        if kw_have:
            reasons.append(_reason("keywords_unstated", "Skills you have but your resume didn't mention",
                                   "Your profile shows these, but the resume you sent didn't use the posting's words for them.",
                                   "medium" if stage == "screening" else "low", kw_have))
            plan.append(_plan("tailor", "Tailor your resume for postings like this",
                              f"Work in what you genuinely have: {', '.join(kw_have[:5])}.", f"/student/jobs/{jid}", "Tailor resume"))
    elif not f.get("tailored") and stage == "screening":
        reasons.append(_reason("untailored", "The resume wasn't checked or tailored for this posting",
                               "A general resume often misses the words screeners look for.", "low"))
        plan.append(_plan("tailor", "Check and tailor your resume before applying",
                          "Run the ATS estimate on the next similar posting and fix what it finds.", f"/student/jobs/{jid}", "Check resume"))
    min_years = job.get("min_years")
    exp_years = (f.get("experience_months") or 0) / 12
    if min_years and exp_years + 0.25 < min_years:
        reasons.append(_reason("experience", f"Asked for {min_years:g}+ years; you have about {exp_years:.1f}",
                               "Experience ranges are often used as a hard filter at screening.", "medium" if stage == "screening" else "low"))
        plan.append(_plan("level", "Aim at fresher and internship roles too",
                          "Roles within your experience range get past screening far more often.", "/student/matches", "See matches"))
    posted, submitted = job.get("posted_at"), f.get("submitted_at")
    if posted and submitted and (submitted - posted).days > 21 and stage == "screening":
        reasons.append(_reason("late", f"Applied {(submitted - posted).days} days after the job was posted",
                               "Many roles are filled from the first few weeks of applicants.", "low"))
        plan.append(_plan("radar", "Apply within the first week",
                          "Track closing dates on the deadline radar and turn on new-match alerts.", "/student/radar", "Open radar"))

    if stage in ("assessment", "interview", "final"):
        topics = f.get("playbook_topics") or []
        have = {s.lower() for s in f.get("student_skills") or []}
        unprepared = [t["topic"] for t in topics if t["share"] >= 30 and t["topic"].lower() not in have][:6]
        if unprepared:
            reasons.append(_reason("playbook_topics", f"Topics {job['company']} often asks about that aren't in your profile",
                                   "From interview experiences other students shared for this company.", "medium", unprepared))
        scores = f.get("prep_scores") or []
        if not scores:
            reasons.append(_reason("no_practice", "No mock interview for this role",
                                   "Practising the likely questions out loud makes the biggest difference at this stage.", "low"))
        elif max(scores) < 60:
            reasons.append(_reason("low_practice", f"Mock interview readiness was {round(max(scores))}/100",
                                   "Your practice answers for this role needed more depth or structure.", "medium"))
        plan.append(_plan("practice", "Practise for the rounds you'll face next",
                          "Run a mock interview built from this job" + (f", covering {', '.join(unprepared[:3])}" if unprepared else "") + ".",
                          f"/student/interview-prep?job={jid}", "Start practice"))
        if "communication" in said:
            plan.append(_plan("communication", "Practise spoken answers",
                              "Use the behavioural and HR rounds in the practice area and record yourself.", "/student/interview-prep", "Practise"))
        plan.append(_plan("share", "Share how the interview went",
                          "It takes two minutes, stays anonymous, and helps the next student who applies here.",
                          f"/student/playbooks/share?application={f['application_id']}", "Share experience"))
    if stage == "final" and not said:
        reasons.append(_reason("final_round", "Final-round decisions are often about fit, budget or headcount",
                               "You cleared the skill checks. Asking for feedback is worth it here.", "low"))
    if not reasons:
        reasons.append(_reason("competition", "No clear gap found",
                               "Your profile fit this role well. At this stage rejections are often about the number of applicants.", "low"))
    if not said:
        plan.append(_plan("feedback", "Ask the recruiter for feedback",
                          "A short, polite note sometimes gets a real answer. Add what they say here and the debrief updates.",
                          f"/inbox?m={f['email_id']}" if f.get("email_id") else None, "Write the note"))
    plan.append(_plan("similar", "Keep going with similar roles", "Apply to your best eligible matches this week.", "/student/matches", "See matches"))

    order = {"high": 0, "medium": 1, "low": 2}
    reasons.sort(key=lambda r: order[r["confidence"]])
    seen, uniq = set(), []
    for p in plan:
        if p["code"] not in seen:
            seen.add(p["code"])
            uniq.append(p)
    return {"stage": stage, "stage_label": STAGE_LABELS[stage], "reasons": reasons[:6], "plan": uniq[:7]}


def patterns(debriefs: list[dict]) -> list[str]:
    """Plain-language patterns across a student's rejections."""
    if len(debriefs) < 2:
        return []
    out = []
    stages = Counter(d["stage"] for d in debriefs)
    stage, n = stages.most_common(1)[0]
    if n / len(debriefs) >= 0.5:
        out.append(f"{n} of your {len(debriefs)} rejections were at the same point: {STAGE_LABELS[stage].lower().removeprefix('rejected ')}.")
    codes = Counter(r["code"] for d in debriefs for r in d["reasons"] if r["confidence"] != "low")
    titles = {"mandatory_gap": "a stated requirement you didn't meet", "missing_skills": "missing required skills",
              "ats_low": "a low resume score for the posting", "keywords_unstated": "skills your resume didn't mention",
              "experience": "experience below what was asked", "playbook_topics": "topics the company usually asks",
              "low_practice": "low mock-interview readiness"}
    for code, c in codes.most_common(2):
        if c >= 2 and code in titles:
            out.append(f"{c} of them point to {titles[code]}.")
    skills = Counter(s for d in debriefs for r in d["reasons"] if r["code"] == "missing_skills" for s in r["evidence"])
    common = [s for s, c in skills.most_common(3) if c >= 2]
    if common:
        out.append(f"Skills that keep coming up: {', '.join(common)}.")
    return out


# ------------------------------------------------------------------ generation
async def generate(db: AsyncSession, app, *, employer_reason: str | None = None, notify_student: bool = True):
    from app.agents.profile_io import get_profile, profile_to_dict
    from app.models import (
        ApplicationHistory,
        ATSAnalysis,
        EmailMessage,
        Interview,
        InterviewPrepSession,
        JobMatch,
        RejectionDebrief,
        ResumeVersion,
        Student,
    )
    from app.services import playbook
    from app.services.events import notify

    job = app.job
    st = await db.get(Student, app.student_id)
    existing = (await db.execute(select(RejectionDebrief).where(RejectionDebrief.application_id == app.id))).scalar_one_or_none()
    if employer_reason is None and existing:
        employer_reason = existing.employer_reason
    m = (await db.execute(select(JobMatch).where(JobMatch.student_id == st.id, JobMatch.job_id == job.id))).scalar_one_or_none()
    ats = (await db.execute(select(ATSAnalysis).where(ATSAnalysis.student_id == st.id, ATSAnalysis.job_id == job.id)
                            .order_by(ATSAnalysis.created_at.desc()).limit(1))).scalar_one_or_none()
    statuses = list((await db.execute(select(ApplicationHistory.to_status).where(ApplicationHistory.application_id == app.id))).scalars())
    ivs = (await db.execute(select(Interview).where(Interview.application_id == app.id))).scalars().all()
    prep = (await db.execute(select(InterviewPrepSession.readiness_score).where(
        InterviewPrepSession.student_id == st.id, InterviewPrepSession.job_id == job.id))).scalars().all()
    tailored = bool(app.resume_version_id) or bool((await db.execute(select(ResumeVersion.id).where(
        ResumeVersion.student_id == st.id, ResumeVersion.job_id == job.id).limit(1))).scalar_one_or_none())
    pd = profile_to_dict(await get_profile(db, st.id))
    email_id = (await db.execute(select(EmailMessage.id).where(EmailMessage.application_id == app.id, EmailMessage.category == "rejection")
                                 .order_by(EmailMessage.received_at.desc()).limit(1))).scalar_one_or_none()
    missing = (m.missing_required if m else []) or []
    demand: dict[str, int] = {}
    if missing:
        rows = (await db.execute(select(JobMatch.missing_required).where(JobMatch.student_id == st.id, JobMatch.job_id != job.id))).scalars()
        cnt = Counter(s for r in rows for s in (r or []))
        demand = {s: cnt.get(s, 0) for s in missing}
    pb = await playbook.build(db, job.company_name)
    exp_months = (pd or {}).get("total_experience_months") or 0
    facts = {
        "application_id": str(app.id), "email_id": str(email_id) if email_id else None,
        "job": {"id": str(job.id), "title": job.title, "company": job.company_name, "posted_at": job.posted_at or job.first_seen_at,
                "min_years": job.experience_min_years},
        "match": {"overall": m.overall, "eligible": m.eligible, "mandatory_gaps": m.mandatory_gaps, "missing_required": m.missing_required,
                  "matched_skills": m.matched_skills} if m else None,
        "ats": {**(ats.before or {}), "missing_supported": (ats.keyword_report or {}).get("missing_supported", [])} if ats else None,
        "tailored": tailored, "statuses": statuses + [app.status], "interviews": [{"round_name": i.round_name, "title": i.title} for i in ivs],
        "submitted_at": app.submitted_at or app.created_at, "prep_scores": [s for s in prep if s is not None],
        "playbook_topics": (pb or {}).get("topics") or [], "student_skills": [s["skill"] for s in (pd or {}).get("skills", [])],
        "experience_months": exp_months, "employer_reason": employer_reason, "skill_demand": demand,
    }
    result = analyze(facts)
    inputs = {"match_overall": m.overall if m else None, "ats_overall": (ats.before or {}).get("overall") if ats else None,
              "interviews": len(ivs), "practice_sessions": len(prep), "playbook_reports": (pb or {}).get("report_count", 0)}
    if existing:
        d = existing
    else:
        d = RejectionDebrief(application_id=app.id, student_id=st.id)
        db.add(d)
    d.stage, d.reasons, d.plan, d.inputs, d.version = result["stage"], result["reasons"], result["plan"], inputs, VERSION
    d.employer_reason = employer_reason
    await db.flush()
    if notify_student and not existing:
        top = result["reasons"][0]["title"] if result["reasons"] else ""
        await notify(db, st.user_id, "application", f"What probably happened: {job.title} at {job.company_name}",
                     f"{result['stage_label']}. Most likely: {top}. See the plan to fix it.",
                     data={"application_id": str(app.id), "link": f"/student/applications/{app.id}#debrief"},
                     dedupe_key=f"debrief:{app.id}")
    return d


def out(d, app=None) -> dict:
    r = {"id": str(d.id), "application_id": str(d.application_id), "stage": d.stage, "stage_label": STAGE_LABELS.get(d.stage, d.stage),
         "reasons": d.reasons, "plan": d.plan, "inputs": d.inputs, "employer_reason": d.employer_reason,
         "created_at": d.created_at.isoformat() if d.created_at else None,
         "updated_at": d.updated_at.isoformat() if d.updated_at else None, "disclaimer": DISCLAIMER}
    if app is not None:
        r["job"] = {"id": str(app.job.id), "title": app.job.title, "company_name": app.job.company_name}
    return r
