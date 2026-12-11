"""Learning & code-growth agent.

With the student's permission it reads their public GitHub repositories, records which architectures and engineering
practices their code already shows (always with the repository and file as evidence), and orders the learning tracks
by what the jobs they match actually ask for. It never edits the resume: GitHub findings are shown as evidence for
the student, not added as skills.
"""
import uuid
from collections import Counter
from datetime import UTC, datetime

from sqlalchemy import select

from app.agents.base import AgentSpec, RunContext, action, register
from app.agents.profile_io import get_profile
from app.core.security import decrypt
from app.models import ConnectedAccount, Job, JobMatch, JobSkill, Student
from app.services import github
from app.services.learning_catalog import TRACKS

SPEC = register(AgentSpec(
    key="learning",
    name="Learning & code-growth agent",
    description="Reads the student's public GitHub repositories (with permission), finds the architectures and practices "
                "their code already shows, with file-level evidence, and builds a learning path ordered by what their "
                "matched jobs ask for, with a hands-on project and real example repositories per track.",
    tools=["github_repositories", "code_signal_scanner", "job_demand", "github_search"],
    permissions=["read:github_public", "read:profile", "read:matches"],
))

MATCHES_CONSIDERED = 60
# GitHub "languages" that aren't a stack you'd build a service in: never suggested as the stack for a project.
NOT_A_STACK = {"css", "scss", "sass", "less", "html", "markdown", "jupyter notebook", "dockerfile", "makefile", "shell",
               "powershell", "batchfile", "tex", "procfile", "hcl", "nix", "vim script", "vim snippet", "roff", "mdx"}


def primary_language(analysis: dict | None) -> str | None:
    return next((x["name"] for x in (analysis or {}).get("languages", []) if x["name"].lower() not in NOT_A_STACK), None)


@action("learning", "analyze_github")
async def analyze_github(ctx: RunContext, *, student_id: uuid.UUID) -> dict:
    st = await ctx.db.get(Student, student_id)
    acct = (await ctx.db.execute(select(ConnectedAccount).where(ConnectedAccount.user_id == st.user_id,
                                                                ConnectedAccount.provider == "github"))).scalar_one_or_none()
    if acct is None or acct.status != "connected" or not acct.username:
        raise ValueError("Connect GitHub first")
    token = decrypt(acct.access_token_enc) if acct.access_token_enc else None
    result = await github.analyze(acct.username, token)
    acct.data = {**(acct.data or {}), "analysis": result}
    acct.last_sync_at = datetime.now(UTC)
    return {"repos_listed": result["repos_listed"], "repos_scanned": result["repos_scanned"],
            "signals": sorted(result["signals"]), "api_calls": result["api_calls"]}


async def job_demand(db, student_id: uuid.UUID) -> tuple[Counter, int]:
    """How many of the student's best-matching jobs mention each track's terms (description + extracted skills)."""
    rows = (await db.execute(select(Job.id, Job.title, Job.description_text).join(JobMatch, JobMatch.job_id == Job.id)
                             .where(JobMatch.student_id == student_id, JobMatch.recommendation != "not_suitable")
                             .order_by(JobMatch.overall.desc()).limit(MATCHES_CONSIDERED))).all()
    if not rows:
        return Counter(), 0
    skills: dict = {}
    for jid, sk in (await db.execute(select(JobSkill.job_id, JobSkill.skill).where(JobSkill.job_id.in_([r[0] for r in rows])))).all():
        skills.setdefault(jid, []).append(sk)
    demand: Counter = Counter()
    for jid, title, desc in rows:
        text = f" {title} {desc or ''} {' '.join(skills.get(jid, []))} ".lower()
        for t in TRACKS:
            if any(term in text for term in t.job_terms):
                demand[t.key] += 1
    return demand, len(rows)


def build_path(tracks, analysis: dict | None, resume_skills: set[str], demand: Counter, jobs_considered: int) -> list[dict]:
    signals = (analysis or {}).get("signals", {})
    lang = primary_language(analysis)
    frameworks = list((analysis or {}).get("frameworks", {}))
    out = []
    for t in tracks:
        evidence = [ev | {"signal": s} for s in t.evidence for ev in signals.get(s, [])]
        on_resume = sorted({term for term in t.job_terms if term in resume_skills})
        status = "practiced" if evidence else "on_resume" if on_resume else "new"
        share = demand.get(t.key, 0) / jobs_considered if jobs_considered else 0
        priority = round(share * 60 + {"new": 25, "on_resume": 15, "practiced": 0}[status]
                         + {"foundation": 10, "intermediate": 5, "advanced": 0}[t.level], 1)
        why = []
        if jobs_considered:
            why.append(f"{demand.get(t.key, 0)} of your top {jobs_considered} matched jobs mention it")
        if status == "practiced":
            why.append(f"Your code already shows it in {len({e['repo'] for e in evidence})} repositor{'y' if len({e['repo'] for e in evidence}) == 1 else 'ies'}")
        elif status == "on_resume":
            why.append("Listed on your resume, but none of your public repositories show it yet")
        else:
            why.append("Not seen in your public repositories yet")
        stack = frameworks[0] if frameworks else lang
        out.append(t.to_dict() | {"status": status, "evidence": evidence[:6], "demand": demand.get(t.key, 0), "priority": priority,
                                  "why": why, "suggested_stack": stack, "on_resume": on_resume})
    out.sort(key=lambda x: -x["priority"])
    return out


async def learning_path(db, student_id: uuid.UUID) -> dict:
    st = await db.get(Student, student_id)
    acct = (await db.execute(select(ConnectedAccount).where(ConnectedAccount.user_id == st.user_id,
                                                            ConnectedAccount.provider == "github"))).scalar_one_or_none()
    analysis = (acct.data or {}).get("analysis") if acct else None
    prof = await get_profile(db, student_id)
    if prof is not None:
        await db.refresh(prof, ["skills"])
    resume_skills = {s.skill.lower() for s in (prof.skills if prof else [])}
    demand, n = await job_demand(db, student_id)
    return {
        "github": None if acct is None else {
            "login": acct.username, "profile_url": acct.profile_url, "avatar_url": acct.avatar_url, "status": acct.status,
            "analyzed_at": (analysis or {}).get("analyzed_at"), "languages": (analysis or {}).get("languages", []),
            "primary_language": primary_language(analysis),
            "frameworks": (analysis or {}).get("frameworks", {}), "repos": (analysis or {}).get("repos", []),
            "repos_listed": (analysis or {}).get("repos_listed", 0), "repos_scanned": (analysis or {}).get("repos_scanned", 0)},
        "jobs_considered": n,
        "tracks": build_path(TRACKS, analysis, resume_skills, demand, n),
    }
