"""Agent 11 — AI Career Intelligence; Agent 12 — AI Interview Preparation."""
import re
import uuid

from sqlalchemy import func, select

from app.agents.base import AgentSpec, RunContext, action, llm_allowed, register
from app.agents.profile_io import get_profile, profile_to_dict
from app.models import CareerReport, InterviewPrepSession, Job, JobSkill
from app.services import llm
from app.services.career_data import BEHAVIORAL, CERTIFICATIONS, CODING, HR, QUESTION_BANK, RESOURCES, ROLE_PROFILES
from app.services.events import usage

CAREER = register(AgentSpec(
    key="career_intelligence", name="AI Career Intelligence Agent",
    description="Recommends career paths and roles from the candidate's skills, measures skill demand from live job "
                "data, and builds a 90-day roadmap with official learning resources, certifications and projects.",
    tools=["role_skill_profiles", "live_skill_demand", "learning_resources", "certification_catalog", "roadmap_builder"],
    permissions=["profile:own:read", "jobs:read"],
))
INTERVIEW = register(AgentSpec(
    key="interview_prep", name="AI Interview Preparation Agent",
    description="Generates job-specific technical, coding, behavioral and HR questions, runs mock interviews, "
                "evaluates answers and computes an interview readiness score.",
    tools=["question_bank", "jd_skill_targeting", "answer_evaluator", "star_analyzer", "llm_evaluator"],
    permissions=["profile:own:read", "jobs:read"],
))


async def skill_demand(db, skills: list[str]) -> dict[str, int]:
    rows = (await db.execute(select(JobSkill.skill, func.count()).join(Job).where(
        Job.is_active.is_(True), JobSkill.skill.in_(skills)).group_by(JobSkill.skill))).all()
    return dict(rows)


@action("career_intelligence", "career_report")
async def career_report(ctx: RunContext, student_id) -> dict:
    db = ctx.db
    prof = await get_profile(db, student_id)
    if not prof:
        raise ValueError("Upload a resume first")
    pd = profile_to_dict(prof)
    have = {s["skill"] for s in pd["skills"]} | {x.title() for x in pd.get("soft_skills", [])}
    roles = []
    for role, spec in ROLE_PROFILES.items():
        core, plus = spec["core"], spec["plus"]
        fit = (sum(1 for s in core if s in have) + 0.5 * sum(1 for s in plus if s in have)) / (len(core) + 0.5 * len(plus))
        roles.append({"role": role, "fit": round(100 * fit), "have": [s for s in core + plus if s in have],
                      "missing_core": [s for s in core if s not in have], "missing_plus": [s for s in plus if s not in have]})
    roles.sort(key=lambda r: -r["fit"])
    top = roles[:3]
    gap_skills = list(dict.fromkeys(s for r in top for s in r["missing_core"] + r["missing_plus"]))[:15]
    demand = await skill_demand(db, gap_skills + list(have))
    gap_skills.sort(key=lambda s: -demand.get(s, 0))
    total_jobs = (await db.execute(select(func.count()).select_from(Job).where(Job.is_active.is_(True)))).scalar_one()
    missing = [{"skill": s, "demand_jobs": demand.get(s, 0), "resources": RESOURCES.get(s, []),
                "certifications": CERTIFICATIONS.get(s, [])} for s in gap_skills]
    certs = list(dict.fromkeys(c for s in gap_skills + list(have) for c in CERTIFICATIONS.get(s, [])))[:6]
    projects = []
    for r in top[:2]:
        need = (r["missing_core"] + r["missing_plus"])[:3]
        base = r["have"][:3]
        if need:
            projects.append({"for_role": r["role"], "title": f"{r['role']} portfolio project using {', '.join(need)}",
                             "description": f"Build and deploy a small but complete project that combines your existing "
                                            f"{', '.join(base) or 'skills'} with {', '.join(need)}. Publish code on GitHub "
                                            f"with a README, tests and a live demo, and add it to your resume only once done."})
    roadmap = [
        {"phase": "Days 1–30", "focus": f"Fundamentals of {', '.join(gap_skills[:2]) or 'your target stack'}",
         "actions": [f"Complete the official tutorial for {s}" for s in gap_skills[:2]] + ["Practice DSA 3x/week"]},
        {"phase": "Days 31–60", "focus": "Build", "actions": [p["title"] for p in projects[:1]] + [f"Learn {s}" for s in gap_skills[2:4]]},
        {"phase": "Days 61–90", "focus": "Prove & apply", "actions": (["Prepare for: " + certs[0]] if certs else []) +
                                                                     ["Update resume with new projects", "Run mock interviews in TalentPilot",
                                                                      "Apply to roles with ≥70% match"]},
    ]
    content = {"recommended_roles": top, "all_roles": roles, "missing_skills": missing, "certifications": certs,
               "projects": projects, "roadmap": roadmap, "market": {"active_jobs_analyzed": total_jobs,
                                                                     "demand_for_your_skills": {s: demand.get(s, 0) for s in sorted(have)}},
               "career_paths": [f"{r['role']} → Senior {r['role'].split(' /')[0]}" for r in top]}
    rep = CareerReport(student_id=student_id, content=content)
    db.add(rep)
    await db.flush()
    return {"report_id": str(rep.id), "top_role": top[0]["role"] if top else None}


def _skills_for(pd: dict, job: Job | None) -> list[str]:
    if job:
        req = [s.skill for s in job.skills if s.importance == "required"] + [s.skill for s in job.skills if s.importance == "preferred"]
        return [s for s in req if s in QUESTION_BANK][:6] or [s["skill"] for s in pd["skills"] if s["skill"] in QUESTION_BANK][:5]
    return [s["skill"] for s in pd["skills"] if s["skill"] in QUESTION_BANK][:6]


@action("interview_prep", "create_session")
async def create_session(ctx: RunContext, student_id, job_id=None) -> dict:
    db = ctx.db
    prof = await get_profile(db, student_id)
    if not prof:
        raise ValueError("Upload a resume first")
    pd = profile_to_dict(prof)
    job = await db.get(Job, job_id) if job_id else None
    qs = []
    for s in _skills_for(pd, job):
        for q in QUESTION_BANK[s][:2]:
            qs.append({"type": "technical", "skill": s, "question": q})
    for q in CODING[:2] if any(s["skill"] in ("Data Structures and Algorithms", "Python", "Java", "C++", "JavaScript") for s in pd["skills"]) else []:
        qs.append({"type": "coding", "skill": "Data Structures and Algorithms", "question": q})
    for q in BEHAVIORAL[:3]:
        qs.append({"type": "behavioral", "skill": None, "question": q})
    for q in HR[:2]:
        qs.append({"type": "hr", "skill": None, "question": q.format(company=job.company_name if job else "this company",
                                                                     title=job.title if job else "target")})
    for p in pd.get("projects", [])[:1]:
        qs.insert(0, {"type": "technical", "skill": None, "question": f"Walk me through your project '{p['name']}'. "
                                                                       f"What was your role, and what would you do differently?"})
    for q in qs:
        q["id"] = uuid.uuid4().hex[:8]
    sess = InterviewPrepSession(student_id=student_id, job_id=job.id if job else None,
                                title=f"Mock interview — {job.title} at {job.company_name}" if job else "General mock interview",
                                questions=qs)
    db.add(sess)
    await db.flush()
    return {"session_id": str(sess.id), "questions": len(qs)}


FILLERS = r"\b(um+|uh+|like|basically|actually|you know|sort of|kind of)\b"
EVAL_SCHEMA = {"type": "object", "properties": {"score": {"type": "integer"}, "strengths": {"type": "array", "items": {"type": "string"}},
                                                "improvements": {"type": "array", "items": {"type": "string"}}}}


def evaluate_rule_based(q: dict, answer: str) -> dict:
    words = len(answer.split())
    strengths, improvements = [], []
    score = 0
    if words >= 60:
        score += 30
        strengths.append("Answer has enough depth.")
    elif words >= 25:
        score += 18
        improvements.append("Add more detail — aim for 60–150 words with a concrete example.")
    else:
        score += 5
        improvements.append("Answer is too short to evaluate well; explain your reasoning and give an example.")
    if words > 300:
        improvements.append("Answer is long; lead with the key point and keep it under ~2 minutes spoken.")
        score -= 5
    low = answer.lower()
    if q["type"] == "behavioral":
        star = {"situation": r"\b(when|situation|context|project|at my|during)\b", "task": r"\b(task|goal|needed to|responsible|had to)\b",
                "action": r"\b(i (built|decided|led|wrote|designed|created|implemented|talked|organized|proposed))\b",
                "result": r"\b(result|outcome|improved|reduced|increased|learned|delivered|achieved|\d+%)\b"}
        hit = [k for k, p in star.items() if re.search(p, low)]
        score += 15 * len(hit)
        if len(hit) == 4:
            strengths.append("Follows the STAR structure (Situation, Task, Action, Result).")
        else:
            improvements.append("Structure with STAR — missing: " + ", ".join(k.title() for k in star if k not in hit) + ".")
    else:
        if re.search(r"\b(for example|e\.g\.|for instance|in my project|i used|i built)\b", low):
            score += 25
            strengths.append("Grounds the answer in a concrete example.")
        else:
            improvements.append("Support the concept with an example from your own projects.")
        if q.get("skill") and q["skill"].lower().split()[0] in low:
            score += 10
        tech_terms = len(re.findall(r"\b[a-z]+(?:\(\)|_[a-z]+|[A-Z][a-z]+)\b|\bO\(n", answer))
        score += min(20, 5 * tech_terms) if q["type"] == "coding" else 15
        if q["type"] == "coding" and not re.search(r"o\(|complexity|time|space", low):
            improvements.append("State the time and space complexity of your approach.")
    fillers = len(re.findall(FILLERS, low))
    if fillers >= 3:
        improvements.append(f"Reduce filler words ({fillers} found) for clearer communication.")
        score -= 5
    else:
        strengths.append("Clear wording with few filler words.")
    return {"score": max(0, min(100, score)), "strengths": strengths, "improvements": improvements, "method": "rules"}


@action("interview_prep", "evaluate_answer")
async def evaluate_answer(ctx: RunContext, session_id, question_id: str, answer: str) -> dict:
    db = ctx.db
    sess = await db.get(InterviewPrepSession, session_id)
    q = next((x for x in sess.questions if x["id"] == question_id), None)
    if q is None:
        raise ValueError("question not found")
    ev = evaluate_rule_based(q, answer)
    if await llm_allowed(db, INTERVIEW.key) and len(answer.split()) >= 10:
        try:
            res = await llm.structured(
                "You are a fair interview coach. Score the candidate's answer 0-100 for correctness, depth, structure "
                "and communication. Be specific and constructive.",
                f"Question ({q['type']}): {q['question']}\n\n" + llm.wrap_untrusted("candidate_answer", answer, 8000),
                EVAL_SCHEMA, effort="low", max_tokens=3000)
            ctx.used_llm(res)
            ev = {**res.data, "score": max(0, min(100, int(res.data["score"]))), "method": "llm"}
            await usage(db, "llm", user_id=ctx.user_id, agent=INTERVIEW.key, input_tokens=res.input_tokens, output_tokens=res.output_tokens)
        except llm.LLMUnavailable:
            pass
    answers = dict(sess.answers or {})
    answers[question_id] = {"answer": answer, "evaluation": ev}
    sess.answers = answers
    scored = [a["evaluation"]["score"] for a in answers.values()]
    coverage = len(scored) / max(1, len(sess.questions))
    sess.readiness_score = round(sum(scored) / len(scored) * (0.5 + 0.5 * coverage), 1)
    if coverage >= 1:
        sess.status = "completed"
    await db.flush()
    return {"evaluation": ev, "readiness_score": sess.readiness_score}
