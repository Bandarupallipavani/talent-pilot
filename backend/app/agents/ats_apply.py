"""Agent 4 — Advanced ATS Resume Optimization; Agent 5 — Intelligent Application."""
from datetime import UTC, datetime

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.agents.base import AgentSpec, RunContext, action, llm_allowed, register
from app.agents.jobs import requirement_from_job
from app.agents.profile_io import candidate_facts, get_profile, profile_to_dict
from app.models import Application, ApplicationHistory, ATSAnalysis, Job, Resume, ResumeVersion, Student, User
from app.services import apply_forms, ats, llm, resume_render, storage
from app.services.apply_forms import draft_why
from app.services.events import notify, usage
from app.services.matching import match

ATS = register(AgentSpec(
    key="ats_optimizer", name="Advanced ATS Resume Optimization Agent",
    description="Scores resume/job compatibility (keywords, skills, education, experience, formatting) and builds "
                "truthful job-specific resumes in PDF and DOCX. Never adds unsubstantiated qualifications.",
    tools=["ats_scorer", "keyword_extractor", "truthful_optimizer", "rewrite_validator", "pdf_renderer", "docx_renderer", "llm_rewrite"],
    permissions=["profile:own:read", "resume_versions:own:write"],
))
APPLY = register(AgentSpec(
    key="application", name="Intelligent Application Agent",
    description="Selects/creates the right resume, drafts a cover letter, reads the employer's real application form "
                "(Greenhouse/Lever) and prepares truthful answers, checks eligibility and missing information, and requests "
                "explicit student approval. After approval the student's browser extension fills the form; the student submits it.",
    tools=["resume_selector", "cover_letter_writer", "employer_form_reader", "answer_planner", "eligibility_checker",
           "browser_extension_autofill", "guided_manual_submission"],
    permissions=["applications:own:write"],
    human_approval=["submit_application"],
))


def jd_dict(job: Job) -> dict:
    req = job.requirement
    return {
        "required_skills": [s.skill for s in job.skills if s.importance == "required"],
        "preferred_skills": [s.skill for s in job.skills if s.importance == "preferred"],
        "education": (req.education if req else {}) or {}, "experience": (req.experience if req else {}) or {},
        "keywords": (req.keywords if req else []) or [], "_raw_text": f"{job.title}\n{job.description_text}",
    }


async def _primary_resume(db: AsyncSession, student_id) -> Resume | None:
    return (await db.execute(select(Resume).where(Resume.student_id == student_id, Resume.status == "parsed")
                             .order_by(Resume.is_primary.desc(), Resume.created_at.desc()).limit(1))).scalar_one_or_none()


@action("ats_optimizer", "analyze")
async def analyze(ctx: RunContext, student_id, job_id) -> dict:
    db = ctx.db
    job = await db.get(Job, job_id)
    prof = await get_profile(db, student_id)
    resume = await _primary_resume(db, student_id)
    if not (job and prof and resume):
        raise ValueError("A parsed resume and an analyzed job are required")
    pd = profile_to_dict(prof)
    jd = jd_dict(job)
    before = ats.score(resume.parsed_text or "", pd, jd, sections_found=(resume.sections or {}).get("found"),
                       mime=resume.mime_type)
    rec = ATSAnalysis(student_id=student_id, job_id=job_id, resume_id=resume.id, before=before,
                      keyword_report={"matched": before["matched_keywords"], "missing": before["missing_keywords"]},
                      suggestions=[i["message"] for i in before["formatting_issues"]])
    db.add(rec)
    await db.flush()
    return {"analysis_id": str(rec.id), "overall": before["overall"]}


REWRITE_SCHEMA = {"type": "object", "properties": {
    "summary": {"type": "string"},
    "bullets": {"type": "array", "items": {"type": "object", "properties": {"index": {"type": "integer"}, "text": {"type": "string"}}}},
}}


@action("ats_optimizer", "optimize")
async def optimize(ctx: RunContext, student_id, job_id) -> dict:
    db = ctx.db
    job = await db.get(Job, job_id)
    prof = await get_profile(db, student_id)
    resume = await _primary_resume(db, student_id)
    if not (job and prof and resume):
        raise ValueError("A parsed resume and an analyzed job are required")
    pd = profile_to_dict(prof)
    jd = jd_dict(job)
    before = ats.score(resume.parsed_text or "", pd, jd, sections_found=(resume.sections or {}).get("found"),
                       mime=resume.mime_type)
    out = ats.optimize(pd, jd, job.title, job.company_name)
    doc = out["document"]
    method = "rules"
    rejected: list[str] = []
    if await llm_allowed(db, ATS.key):
        allowed = {s["skill"] for s in pd["skills"]}
        flat = [(ei, bi, b) for ei, e in enumerate(doc["experience"]) for bi, b in enumerate(e["bullets"])]
        try:
            res = await llm.structured(
                "You improve resume wording for clarity and ATS readability. HARD RULES: never add skills, tools, "
                "numbers, employers, titles or achievements that are not in the original text; only rephrase, start "
                "bullets with strong action verbs, and use the job's terminology for skills the candidate already has.",
                f"Target role: {job.title} at {job.company_name}\nJob keywords: {', '.join(k['term'] for k in jd['keywords'][:20])}\n"
                f"Candidate skills (the ONLY skills you may mention): {', '.join(sorted(allowed))}\n\n"
                f"Current summary:\n{doc['summary']}\n\nBullets:\n" + "\n".join(f"[{i}] {b}" for i, (_, _, b) in enumerate(flat)),
                REWRITE_SCHEMA, effort="medium")
            ctx.used_llm(res)
            await usage(db, "llm", user_id=ctx.user_id, agent=ATS.key, input_tokens=res.input_tokens, output_tokens=res.output_tokens)
            ok, why = ats.validate_rewrite(doc["summary"], res.data.get("summary", ""), allowed)
            if ok and res.data.get("summary"):
                doc["summary"] = res.data["summary"]
                method = "hybrid"
            elif res.data.get("summary"):
                rejected.append(f"summary: {why}")
            for item in res.data.get("bullets", []):
                i = item.get("index")
                if not isinstance(i, int) or not (0 <= i < len(flat)):
                    continue
                ei, bi, orig = flat[i]
                ok, why = ats.validate_rewrite(orig, item.get("text", ""), allowed)
                if ok and item.get("text"):
                    doc["experience"][ei]["bullets"][bi] = item["text"]
                    method = "hybrid"
                else:
                    rejected.append(f"bullet {i}: {why}")
            if method == "hybrid":
                out["changes"].append("Polished summary and bullet wording with AI (each rewrite verified to add no new facts).")
        except llm.LLMUnavailable:
            pass
    after = ats.score(ats.document_text(doc), pd, jd, structured_doc=True)
    # Formatting of a generated resume is evaluated on its own structure; carry over the profile-length check.
    n = (await db.execute(select(func.count()).select_from(ResumeVersion)
                          .where(ResumeVersion.student_id == student_id, ResumeVersion.job_id == job_id))).scalar_one()
    rv = ResumeVersion(student_id=student_id, resume_id=resume.id, job_id=job_id, version_no=n + 1,
                       title=f"{job.title} — {job.company_name}", content=doc, changes=out["changes"],
                       ats_before=before["overall"], ats_after=after["overall"], method=method)
    pdf = resume_render.render_pdf(doc)
    docx = resume_render.render_docx(doc)
    rv.pdf_key = storage.put(f"versions/{student_id}", pdf, ".pdf")
    rv.docx_key = storage.put(f"versions/{student_id}", docx, ".docx")
    db.add(rv)
    await db.flush()
    rec = ATSAnalysis(student_id=student_id, job_id=job_id, resume_id=resume.id, resume_version_id=rv.id,
                      before=before, after=after, method=method,
                      keyword_report={"matched_before": before["matched_keywords"], "missing_before": before["missing_keywords"],
                                      "matched_after": after["matched_keywords"], **out["keyword_report"],
                                      "rejected_ai_rewrites": rejected},
                      suggestions=out["suggestions"] + [i["message"] for i in after["formatting_issues"]])
    db.add(rec)
    await usage(db, "optimization", user_id=ctx.user_id, agent=ATS.key, credits=1)
    await db.flush()
    return {"version_id": str(rv.id), "analysis_id": str(rec.id), "before": before["overall"], "after": after["overall"],
            "method": method}


# ------------------------------------------------------------------ applications
STAGES = ["discovered", "analyzed", "resume_optimized", "awaiting_approval", "prepared", "applied", "under_review",
          "shortlisted", "interview_scheduled", "selected", "rejected", "offer_received", "joined", "withdrawn"]


async def set_status(db: AsyncSession, app: Application, to: str, *, user_id=None, agent: str | None = None,
                     note: str | None = None) -> None:
    if to not in STAGES:
        raise ValueError(f"invalid stage {to}")
    if to == "applied" and app.approval_status != "approved":
        raise PermissionError("An application can only be marked applied after the student approves it")
    if app.status == to:
        return
    db.add(ApplicationHistory(application_id=app.id, from_status=app.status, to_status=to, actor_user_id=user_id,
                              actor_agent=agent, note=note, at=datetime.now(UTC)))
    app.status = to
    if to == "rejected":
        # Work out what probably happened while the details are fresh. A failure here must never block the status change.
        import logging

        from app.services import debrief

        await db.flush()  # outside the savepoint, so a rollback below can't undo the status change
        try:
            async with db.begin_nested():
                await debrief.generate(db, app)
        except Exception:
            logging.getLogger("talentpilot.debrief").exception("debrief failed for application %s", app.id)


def cover_letter(pd: dict, job: Job, m: dict) -> str:
    name = pd.get("full_name") or ""
    deg = next((e for e in pd.get("education", []) if e.get("degree")), None)
    skills = m["matched_skills"][:5]
    proj = pd.get("projects", [])[:1]
    exp = next((e for e in pd.get("experience", []) if e.get("title")), None)
    paras = [f"Dear Hiring Team at {job.company_name},",
             f"I am writing to apply for the {job.title} position."
             + (f" I am a {deg['degree']} candidate" + (f" from {deg['institution']}" if deg.get("institution") else "") + "." if deg else "")]
    if skills:
        paras.append(f"My background includes hands-on work with {', '.join(skills[:-1]) + ' and ' + skills[-1] if len(skills) > 1 else skills[0]}, "
                     f"which align with the requirements of this role.")
    if exp:
        paras.append(f"As {exp['title']}" + (f" at {exp['company']}" if exp.get("company") else "") +
                     (f", I {exp['bullets'][0][0].lower() + exp['bullets'][0][1:]}" if exp.get("bullets") else ", I gained practical industry experience.")
                     .rstrip(".") + ".")
    if proj:
        paras.append(f"I also built {proj[0]['name']}" + (f" using {', '.join(proj[0]['technologies'][:4])}" if proj[0].get("technologies") else "") + ".")
    paras.append(f"I would welcome the opportunity to contribute to {job.company_name}. Thank you for your time and consideration.")
    paras.append(f"Sincerely,\n{name}")
    return "\n\n".join(paras)


@action("application", "prepare")
async def prepare(ctx: RunContext, student_id, job_id) -> dict:
    db = ctx.db
    student = await db.get(Student, student_id)
    job = await db.get(Job, job_id)
    prof = await get_profile(db, student_id)
    if not (job and prof):
        raise ValueError("Profile and job required")
    pd = profile_to_dict(prof)
    app = (await db.execute(select(Application).where(Application.student_id == student_id,
                                                      Application.job_id == job_id))).scalar_one_or_none()
    if app is None:
        app = Application(student_id=student_id, job_id=job_id, status="discovered")
        db.add(app)
        await db.flush()
    if app.status in ("applied", "under_review", "shortlisted", "interview_scheduled", "selected", "offer_received", "joined"):
        return {"application_id": str(app.id), "status": app.status, "note": "already submitted"}
    m = match(candidate_facts(pd, student.preferences, prof.embedding), requirement_from_job(job))
    await set_status(db, app, "analyzed", agent=APPLY.key)
    rv = (await db.execute(select(ResumeVersion).where(ResumeVersion.student_id == student_id, ResumeVersion.job_id == job_id)
                           .order_by(ResumeVersion.created_at.desc()).limit(1))).scalar_one_or_none()
    if rv is None:
        res = await optimize(RunContext(db=db, org_id=ctx.org_id, user_id=ctx.user_id), student_id=student_id, job_id=job_id)
        rv = await db.get(ResumeVersion, res["version_id"])
    app.resume_version_id = rv.id
    await set_status(db, app, "resume_optimized", agent=APPLY.key)
    app.cover_letter = app.cover_letter or cover_letter(pd, job, m)
    missing = []
    for f, label in (("full_name", "Full name"), ("email", "Email"), ("phone", "Phone number")):
        if not pd.get(f):
            missing.append(label)
    if not student.linkedin_url and not (pd.get("links") or {}).get("linkedin"):
        missing.append("LinkedIn profile URL (often requested)")
    req = job.requirement
    app.eligibility = {"eligible": m["eligible"], "gaps": m["mandatory_gaps"], "recommendation": m["recommendation"],
                       "notes": (req.eligibility if req else [])}
    app.missing_info = missing
    # Read the employer's real form so answers line up with its actual questions (Greenhouse / Lever).
    form = await apply_forms.fetch_form(job)
    if form:
        user = await db.get(User, student.user_id)
        planned = apply_forms.plan_answers(form, pd, student, job, app.cover_letter, m["matched_skills"],
                                           account_email=user.email if user else None)
        # Keep anything the student already wrote themselves when the form is re-read.
        mine = {a.get("key"): a for a in (app.answers or []) if a.get("key") and a.get("source") == "you"}
        app.answers = [({**p, "answer": mine[p["key"]]["answer"], "source": "you"} if p["key"] in mine else p) for p in planned]
        app.form_schema = {"ats": form["ats"], "url": form["url"], "fields": len(form["fields"]),
                           "voluntary_sections": form["voluntary_sections"], "fetched_at": form["fetched_at"]}
        todo = apply_forms.unanswered_required(app.answers)
        if todo:
            missing.append(f"{len(todo)} required question{'s' if len(todo) != 1 else ''} on the employer's form need your answer")
    else:
        app.form_schema = {}
        app.answers = app.answers or [
            {"question": "Why are you interested in this role?", "answer": draft_why(pd, job, m["matched_skills"]),
             "source": "drafted", "type": "textarea", "required": False},
            {"question": "Notice period / availability", "answer": "", "source": "needs_you", "type": "text", "required": False},
            {"question": "Expected compensation", "answer": "", "source": "needs_you", "type": "text", "required": False},
        ]
    app.missing_info = list(missing)
    app.submission_method = "guided_manual" if job.apply_method == "external_manual" else "employer_portal"
    app.approval_status = "pending"
    await set_status(db, app, "awaiting_approval", agent=APPLY.key, note="Prepared by Application Agent; awaiting student approval")
    await notify(db, student.user_id, "approval", f"Application ready for review: {job.title}",
                 f"{job.company_name} — review the tailored resume (ATS est. {rv.ats_after:.0f}%) and cover letter, then approve.",
                 data={"application_id": str(app.id), "link": f"/student/applications/{app.id}"}, priority="high",
                 dedupe_key=f"approval:{app.id}:{rv.id}")
    await db.flush()
    return {"application_id": str(app.id), "status": app.status, "eligible": m["eligible"], "resume_version_id": str(rv.id)}
