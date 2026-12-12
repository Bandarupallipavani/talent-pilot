"""Company interview playbooks, built from interview experiences students share.

Privacy: a playbook never shows who contributed. Free text is scrubbed of emails, phone numbers and links when it is
saved, the interview date is kept to the month, and outcome rates and per-report months are only shown once at least
MIN_CONTRIBUTORS different students have contributed, so a single report can't be traced back to one person.
"""
import re
from collections import Counter
from datetime import UTC, datetime, timedelta

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import InterviewReport, Job, JobSkill
from app.services import skills_taxonomy as tax
from app.services.email_classifier import detect_injection
from app.services.linkedin import norm_company

MIN_CONTRIBUTORS = 3
ROUND_KINDS = {
    "online_test": "Online assessment", "coding": "Coding round", "technical": "Technical interview",
    "system_design": "System design", "group_discussion": "Group discussion", "assignment": "Take-home assignment",
    "managerial": "Managerial round", "hr": "HR round", "other": "Other round",
}
OUTCOMES = ("selected", "rejected", "waiting", "withdrew")
_EMAIL = re.compile(r"[\w.+-]+@[\w-]+(\.[\w-]+)+")
_PHONE = re.compile(r"(?<!\d)(\+?\d[\d\s().-]{8,}\d)(?!\d)")
_URL = re.compile(r"\b(https?://|www\.)\S+", re.I)


def scrub(text: str | None, limit: int) -> str:
    """Remove contact details and links, collapse whitespace."""
    t = _EMAIL.sub("[email removed]", text or "")
    t = _URL.sub("[link removed]", t)
    t = _PHONE.sub("[number removed]", t)
    return re.sub(r"[ \t]+", " ", t).strip()[:limit]


def clean_topic(t: str) -> str | None:
    t = re.sub(r"[^\w#+./ &()-]", "", (t or "").strip())[:60].strip()
    if len(t) < 2:
        return None
    if canon := tax.canonical(t):
        return canon
    if t.isalpha() and t.islower() and len(t) <= 4:
        return t.upper()  # dp, oop, dbms, os → DP, OOP, DBMS, OS
    return t[:1].upper() + t[1:]


def clean_rounds(rounds: list[dict]) -> list[dict]:
    out = []
    for r in rounds[:10]:
        kind = r.get("kind") if r.get("kind") in ROUND_KINDS else "other"
        topics, seen = [], set()
        for t in (r.get("topics") or [])[:15]:
            c = clean_topic(str(t))
            if c and c.lower() not in seen:
                seen.add(c.lower())
                topics.append(c)
        questions = [q for q in (scrub(str(q), 400) for q in (r.get("questions") or [])[:15]) if len(q) >= 8]
        dur = r.get("duration_minutes")
        out.append({"kind": kind, "name": scrub(r.get("name"), 80) or ROUND_KINDS[kind], "topics": topics, "questions": questions,
                    "duration_minutes": int(dur) if isinstance(dur, (int, float)) and 0 < dur <= 600 else None,
                    "notes": scrub(r.get("notes"), 1000) or None})
    return out


def moderation_flags(rounds: list[dict], tips: str | None) -> list[str]:
    text = " ".join([tips or ""] + [" ".join(r["questions"]) + " " + (r["notes"] or "") for r in rounds])
    flags = []
    if detect_injection(text):
        flags.append("instructions_in_text")
    if re.search(r"\b(leaked|paper leak|answer key|dump)\b", text, re.I):
        flags.append("possible_leak")
    return flags


# ------------------------------------------------------------------ aggregation
def _published(company_norm: str):
    return select(InterviewReport).where(InterviewReport.company_norm == company_norm, InterviewReport.status == "published")


async def build(db: AsyncSession, company: str, *, since_months: int = 36) -> dict | None:
    cn = norm_company(company)
    if not cn:
        return None
    since = (datetime.now(UTC) - timedelta(days=since_months * 31)).date()
    reports = (await db.execute(_published(cn).where(InterviewReport.interviewed_on >= since)
                                .order_by(InterviewReport.interviewed_on.desc()))).scalars().all()
    demand = await company_skill_demand(db, cn)
    if not reports:
        return {"company": company, "company_norm": cn, "report_count": 0, "contributors": 0, "job_skills": demand}
    contributors = len({r.student_id for r in reports})
    enough = contributors >= MIN_CONTRIBUTORS
    names = Counter(r.company_name for r in reports)

    # Typical process: the most common number of rounds, and how often each kind of round appears.
    kind_reports = Counter()
    topic_count: Counter = Counter()
    topic_round: dict[str, Counter] = {}
    q_seen: dict[str, dict] = {}
    for r in reports:
        kinds = {x["kind"] for x in r.rounds}
        kind_reports.update(kinds)
        for x in r.rounds:
            for t in x["topics"]:
                topic_count[t] += 1
                topic_round.setdefault(t, Counter())[x["kind"]] += 1
            for q in x["questions"]:
                key = re.sub(r"\W+", " ", q.lower()).strip()
                if key in q_seen:
                    q_seen[key]["count"] += 1
                else:
                    q_seen[key] = {"question": q, "round": x["kind"], "round_label": ROUND_KINDS[x["kind"]], "count": 1,
                                   "role": r.role_title}
    seq_len = Counter(len(r.rounds) for r in reports if r.rounds).most_common(1)
    # Order of kinds: average position across reports.
    pos: dict[str, list[int]] = {}
    for r in reports:
        for i, x in enumerate(r.rounds):
            pos.setdefault(x["kind"], []).append(i)
    typical = sorted(((k, sum(v) / len(v)) for k, v in pos.items() if kind_reports[k] / len(reports) >= 0.34), key=lambda kv: kv[1])
    rounds = [{"kind": k, "label": ROUND_KINDS[k], "share": round(100 * kind_reports[k] / len(reports))} for k, _ in typical]
    durations = [x["duration_minutes"] for r in reports for x in r.rounds if x["duration_minutes"]]

    out = {
        "company": names.most_common(1)[0][0], "company_norm": cn, "report_count": len(reports), "contributors": contributors,
        "typical_rounds": rounds, "typical_round_count": seq_len[0][0] if seq_len else None,
        "avg_round_minutes": round(sum(durations) / len(durations)) if durations else None,
        "difficulty": round(sum(r.difficulty for r in reports) / len(reports), 1),
        "topics": [{"topic": t, "count": n, "share": round(100 * n / len(reports)), "rounds": [ROUND_KINDS[k] for k, _ in topic_round[t].most_common(2)]}
                   for t, n in topic_count.most_common(25)],
        "questions": sorted(q_seen.values(), key=lambda q: -q["count"])[:40],
        "tips": [scrub(r.tips, 1000) for r in reports if r.tips][:8],
        "roles": [{"role": k, "count": v} for k, v in Counter(r.role_title for r in reports).most_common(6)],
        "modes": dict(Counter(r.mode for r in reports)),
        "job_skills": demand,
        "latest_month": reports[0].interviewed_on.strftime("%b %Y") if enough else None,
        "outcomes": dict(Counter(r.outcome for r in reports)) if enough else None,
        "min_contributors": MIN_CONTRIBUTORS,
    }
    return out


async def company_skill_demand(db: AsyncSession, company_norm: str, limit: int = 12) -> list[dict]:
    """Skills the company's active postings ask for most (real data that exists before anyone shares a report)."""
    jobs = (await db.execute(select(Job.id, Job.company_name).where(Job.is_active.is_(True), Job.duplicate_of_id.is_(None))
                             .where(func.lower(Job.company_name).contains(company_norm.split()[0])).limit(500))).all()
    ids = [j.id for j in jobs if norm_company(j.company_name) == company_norm]
    if not ids:
        return []
    rows = (await db.execute(select(JobSkill.skill, func.count()).where(JobSkill.job_id.in_(ids), JobSkill.importance == "required")
                             .group_by(JobSkill.skill).order_by(func.count().desc()).limit(limit))).all()
    return [{"skill": s, "jobs": n, "of": len(ids)} for s, n in rows]


async def companies(db: AsyncSession, q: str | None = None, limit: int = 60) -> list[dict]:
    qy = (select(InterviewReport.company_norm, func.max(InterviewReport.company_name), func.count(),
                 func.count(func.distinct(InterviewReport.student_id)), func.avg(InterviewReport.difficulty),
                 func.max(InterviewReport.interviewed_on))
          .where(InterviewReport.status == "published").group_by(InterviewReport.company_norm))
    if q:
        qy = qy.where(InterviewReport.company_norm.contains(norm_company(q) or q.lower()))
    rows = (await db.execute(qy.order_by(func.count().desc()).limit(limit))).all()
    return [{"company_norm": cn, "company": name, "report_count": n, "contributors": c, "difficulty": round(float(d), 1),
             "latest_month": last.strftime("%b %Y") if c >= MIN_CONTRIBUTORS else None} for cn, name, n, c, d, last in rows]


async def ask_for_reports(db: AsyncSession, now: datetime | None = None) -> int:
    """A few hours after an interview, invite the student to share it (once per interview, never if already shared)."""
    from app.models import Interview, Student
    from app.services.events import notify

    now = now or datetime.now(UTC)
    shared = select(InterviewReport.interview_id).where(InterviewReport.interview_id.is_not(None))
    ivs = (await db.execute(select(Interview).where(
        Interview.status.in_(["scheduled", "completed"]), Interview.scheduled_at.between(now - timedelta(days=5), now - timedelta(hours=3)),
        Interview.id.not_in(shared)).limit(500))).scalars().all()
    sent = 0
    for iv in ivs:
        st = await db.get(Student, iv.student_id)
        if not st:
            continue
        n = await notify(db, st.user_id, "interview", f"How did it go? {iv.title}",
                         "Share the rounds and questions in two minutes. It stays anonymous and helps the next student preparing for this company.",
                         data={"link": f"/student/playbooks/share?interview={iv.id}"}, dedupe_key=f"ivshare:{iv.id}")
        sent += n is not None
    return sent


async def common_topics(db: AsyncSession, company: str, limit: int = 12) -> list[str]:
    """The company's most-asked topics, for sending to the practice area with a job description."""
    p = await build(db, company)
    if not p or not p.get("topics"):
        return []
    return [t["topic"] for t in p["topics"] if not detect_injection(t["topic"])][:limit]
