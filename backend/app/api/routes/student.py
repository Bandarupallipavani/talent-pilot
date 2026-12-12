import uuid
from datetime import UTC, datetime
from typing import Literal

from fastapi import APIRouter, Depends, File, HTTPException, Query, Request, UploadFile
from fastapi.responses import Response
from pydantic import BaseModel, Field
from sqlalchemy import and_, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.agents import ats_apply, career, orchestrator
from app.agents.base import AgentDisabled, RunContext
from app.agents.profile_io import get_profile, profile_to_dict
from app.api.common import paginate, row, rows
from app.core.config import settings
from app.core.db import get_db
from app.core.deps import Principal, current_student, get_principal, require_role
from app.models import (
    Application,
    ApplicationHistory,
    ATSAnalysis,
    CareerReport,
    Interview,
    InterviewPrepSession,
    Job,
    JobMatch,
    JobMonitor,
    Organization,
    Resume,
    ResumeVersion,
    Student,
    StudentConsent,
    StudentSkill,
    WorkflowRun,
)
from app.services import apply_forms, documents, eligibility, radar, scam, storage
from app.services import skills_taxonomy as tax
from app.services.ats import DISCLAIMER
from app.services.events import audit
from app.services.matching import RECOMMENDATION_TEXT
from app.services.text import sha256

router = APIRouter(prefix="/student", tags=["student"], dependencies=[Depends(require_role("student"))])


# ------------------------------------------------------------------ profile & preferences
class StudentUpdate(BaseModel):
    phone: str | None = Field(default=None, max_length=40)
    location: str | None = Field(default=None, max_length=200)
    linkedin_url: str | None = Field(default=None, max_length=300)
    github_url: str | None = Field(default=None, max_length=300)
    portfolio_url: str | None = Field(default=None, max_length=300)
    preferences: dict | None = None
    auto_prepare_applications: bool | None = None


PREF_KEYS = {"titles", "locations", "work_modes", "employment_types", "industries", "company_types", "min_salary",
             "currency", "experience_level", "posted_within_days", "keywords"}


@router.get("/me")
async def get_me(st: Student = Depends(current_student), db: AsyncSession = Depends(get_db)):
    prof = await get_profile(db, st.id)
    agency = await db.get(Organization, st.agency_org_id) if st.agency_org_id else None
    return {"student": row(st), "profile": profile_to_dict(prof), "agency": {"id": str(agency.id), "name": agency.name} if agency else None}


@router.patch("/me")
async def update_me(body: StudentUpdate, st: Student = Depends(current_student), db: AsyncSession = Depends(get_db)):
    data = body.model_dump(exclude_unset=True)
    if "preferences" in data:
        prefs = {k: v for k, v in (data.pop("preferences") or {}).items() if k in PREF_KEYS}
        st.preferences = {**(st.preferences or {}), **prefs}
    for k, v in data.items():
        setattr(st, k, v)
    await db.flush()
    await orchestrator.enqueue(db, "job_rematch", {"student_id": st.id}, org_id=st.org_id, user_id=st.user_id,
                               idempotency_key=f"rematch:{st.id}:{int(datetime.now(UTC).timestamp() // 120)}")
    return row(st)


class ProfileEdit(BaseModel):
    headline: str | None = Field(default=None, max_length=300)
    summary: str | None = Field(default=None, max_length=3000)
    preferred_titles: list[str] | None = None
    career_interests: list[str] | None = None
    add_skills: list[str] = []
    remove_skills: list[str] = []


@router.patch("/profile")
async def edit_profile(body: ProfileEdit, st: Student = Depends(current_student), db: AsyncSession = Depends(get_db)):
    prof = await get_profile(db, st.id)
    if not prof:
        raise HTTPException(400, "Upload a resume first")
    for k in ("headline", "summary", "preferred_titles", "career_interests"):
        v = getattr(body, k)
        if v is not None:
            setattr(prof, k, v[:10] if isinstance(v, list) else v)
    existing = {s.skill for s in prof.skills}
    for s in body.add_skills[:30]:
        n = tax.normalize_skill(s)
        if n and n not in existing:
            prof.skills.append(StudentSkill(skill=n, category=tax.category(n), evidence=["self_reported"], source="user"))
            existing.add(n)
    rm = {tax.normalize_skill(s) for s in body.remove_skills}
    prof.skills = [s for s in prof.skills if s.skill not in rm]
    await db.flush()
    await db.refresh(prof, ["skills", "education", "certifications", "projects", "experiences"])
    return profile_to_dict(prof)


# ------------------------------------------------------------------ resumes
@router.post("/resumes")
async def upload_resume(request: Request, file: UploadFile = File(...), label: str | None = None,
                        st: Student = Depends(current_student), db: AsyncSession = Depends(get_db)):
    data = await file.read(settings.max_upload_mb * 1024 * 1024 + 1)
    if len(data) > settings.max_upload_mb * 1024 * 1024:
        raise HTTPException(413, f"File exceeds {settings.max_upload_mb} MB")
    if not data:
        raise HTTPException(400, "Empty file")
    try:
        mime = documents.sniff_mime(data, file.filename or "")
    except documents.RejectedFile as e:
        raise HTTPException(415, str(e))
    digest = sha256(data)
    dup = (await db.execute(select(Resume).where(Resume.student_id == st.id, Resume.sha256 == digest))).scalar_one_or_none()
    if dup:
        raise HTTPException(409, "You've already uploaded this exact file")
    count = (await db.execute(select(func.count()).select_from(Resume).where(Resume.student_id == st.id))).scalar_one()
    fname = (file.filename or "resume").replace("/", "_").replace("\\", "_")[:200]
    r = Resume(student_id=st.id, filename=fname, mime_type=mime, size_bytes=len(data), sha256=digest,
               storage_key=storage.put(f"resumes/{st.id}", data, documents.ALLOWED[mime]), status="uploaded",
               is_primary=count == 0, label=label)
    db.add(r)
    await db.flush()
    run_id = await orchestrator.enqueue(db, "student_onboarding", {"resume_id": r.id, "student_id": st.id}, org_id=st.org_id,
                                        user_id=st.user_id, subject_type="resume", subject_id=r.id, idempotency_key=f"resume:{r.id}")
    await audit(db, "resume.uploaded", actor_user_id=st.user_id, org_id=st.org_id, target_type="resume", target_id=r.id)
    return {"resume": row(r, exclude={"parsed_text"}), "workflow_run_id": str(run_id)}


@router.get("/resumes")
async def list_resumes(st: Student = Depends(current_student), db: AsyncSession = Depends(get_db)):
    rs = (await db.execute(select(Resume).where(Resume.student_id == st.id).order_by(Resume.created_at.desc()))).scalars().all()
    return rows(rs, exclude={"parsed_text"})


@router.get("/resumes/{rid}")
async def get_resume(rid: uuid.UUID, st: Student = Depends(current_student), db: AsyncSession = Depends(get_db)):
    r = await db.get(Resume, rid)
    if not r or r.student_id != st.id:
        raise HTTPException(404, "Resume not found")
    return row(r)


@router.post("/resumes/{rid}/primary")
async def set_primary(rid: uuid.UUID, st: Student = Depends(current_student), db: AsyncSession = Depends(get_db)):
    r = await db.get(Resume, rid)
    if not r or r.student_id != st.id or r.status != "parsed":
        raise HTTPException(404, "Parsed resume not found")
    for o in (await db.execute(select(Resume).where(Resume.student_id == st.id))).scalars():
        o.is_primary = o.id == rid
    await orchestrator.enqueue(db, "student_onboarding", {"resume_id": r.id, "student_id": st.id}, org_id=st.org_id,
                               user_id=st.user_id, idempotency_key=f"resume:{r.id}:primary:{int(datetime.now(UTC).timestamp())}")
    return {"ok": True}


@router.post("/resumes/{rid}/reprocess")
async def reprocess(rid: uuid.UUID, st: Student = Depends(current_student), db: AsyncSession = Depends(get_db)):
    r = await db.get(Resume, rid)
    if not r or r.student_id != st.id or r.status == "rejected":
        raise HTTPException(404, "Resume not found")
    rid_ = await orchestrator.enqueue(db, "student_onboarding", {"resume_id": r.id, "student_id": st.id}, org_id=st.org_id,
                                      user_id=st.user_id, idempotency_key=f"resume:{r.id}:re:{int(datetime.now(UTC).timestamp())}")
    return {"workflow_run_id": str(rid_)}


@router.delete("/resumes/{rid}")
async def delete_resume(rid: uuid.UUID, st: Student = Depends(current_student), db: AsyncSession = Depends(get_db)):
    r = await db.get(Resume, rid)
    if not r or r.student_id != st.id:
        raise HTTPException(404, "Resume not found")
    storage.delete(r.storage_key)
    await db.delete(r)
    await audit(db, "resume.deleted", actor_user_id=st.user_id, org_id=st.org_id, target_id=rid)
    return {"ok": True}


@router.get("/resumes/{rid}/download")
async def download_resume(rid: uuid.UUID, st: Student = Depends(current_student), db: AsyncSession = Depends(get_db)):
    r = await db.get(Resume, rid)
    if not r or r.student_id != st.id or r.status == "rejected":
        raise HTTPException(404, "Resume not found")
    return Response(storage.get(r.storage_key), media_type=r.mime_type,
                    headers={"Content-Disposition": f'attachment; filename="{r.filename}"'})


# ------------------------------------------------------------------ dashboard
@router.get("/dashboard")
async def dashboard(st: Student = Depends(current_student), db: AsyncSession = Depends(get_db)):
    prof = await get_profile(db, st.id)
    counts = dict((await db.execute(select(Application.status, func.count()).where(Application.student_id == st.id)
                                    .group_by(Application.status))).all())
    applied_states = ["applied", "under_review", "shortlisted", "interview_scheduled", "selected", "offer_received", "joined", "rejected"]
    matches_q = select(func.count(), func.avg(JobMatch.overall), func.max(JobMatch.overall)).where(JobMatch.student_id == st.id, JobMatch.eligible.is_(True))
    n_match, avg_match, best = (await db.execute(matches_q)).one()
    new_opps = (await db.execute(select(func.count()).select_from(JobMatch).join(Job).where(
        JobMatch.student_id == st.id, JobMatch.overall >= 60, JobMatch.eligible.is_(True),
        Job.first_seen_at >= func.now() - func.make_interval(0, 0, 0, 7)))).scalar_one()
    latest_ats = (await db.execute(select(ATSAnalysis).where(ATSAnalysis.student_id == st.id).order_by(ATSAnalysis.created_at.desc()).limit(1))).scalar_one_or_none()
    interviews = (await db.execute(select(func.count()).select_from(Interview).where(Interview.student_id == st.id,
                                                                                   Interview.status == "scheduled",
                                                                                   Interview.scheduled_at >= func.now()))).scalar_one()
    top = (await db.execute(select(JobMatch).join(Job).where(JobMatch.student_id == st.id, JobMatch.eligible.is_(True), Job.is_active.is_(True),
                                                             JobMatch.status != "dismissed")
                            .order_by(JobMatch.overall.desc()).limit(5))).scalars().all()
    trend = (await db.execute(select(func.date_trunc("day", Job.first_seen_at).label("d"), func.count()).select_from(JobMatch).join(Job)
                              .where(JobMatch.student_id == st.id, JobMatch.overall >= 50, Job.first_seen_at >= func.now() - func.make_interval(0, 0, 0, 14))
                              .group_by("d").order_by("d"))).all()
    mon = (await db.execute(select(JobMonitor).where(JobMonitor.student_id == st.id))).scalar_one_or_none()
    return {
        "profile_completion": prof.completeness if prof else 0,
        "has_resume": prof is not None,
        "resume_ats": latest_ats.after.get("overall") if latest_ats and latest_ats.after else (latest_ats.before.get("overall") if latest_ats else None),
        "avg_job_match": round(avg_match, 1) if avg_match else None, "best_job_match": round(best, 1) if best else None,
        "total_jobs_discovered": n_match, "new_opportunities": new_opps,
        "applications_prepared": sum(counts.get(s, 0) for s in ["awaiting_approval", "prepared"]),
        "applications_submitted": sum(counts.get(s, 0) for s in applied_states),
        "interviews_scheduled": interviews, "shortlisted": counts.get("shortlisted", 0) + counts.get("interview_scheduled", 0),
        "offers_received": counts.get("offer_received", 0) + counts.get("joined", 0),
        "pipeline": counts, "top_matches": [match_out(m) for m in top],
        "discovery_trend": [{"date": d.date().isoformat(), "count": c} for d, c in trend],
        "monitor": row(mon) if mon else None, "missing_sections": prof.missing_sections if prof else [],
    }


def academic_check(j: Job, acad: dict) -> dict:
    checks = eligibility.evaluate(j.requirement.academic_criteria if j.requirement else None, acad)
    return {**eligibility.summarize(checks), "checks": checks}


def match_out(m: JobMatch, acad: dict | None = None) -> dict:
    j = m.job
    extra = {}
    if acad is not None:
        s = academic_check(j, acad)
        extra["academic"] = {"status": s["status"], "unknown": s["unknown"], "failed": s["failed"]}
    return {**row(m), **extra, "recommendation_text": RECOMMENDATION_TEXT.get(m.recommendation),
            "job": {"id": str(j.id), "title": j.title, "company_name": j.company_name, "location": j.location,
                    "work_mode": j.work_mode, "employment_type": j.employment_type, "experience_level": j.experience_level,
                    "posted_at": j.posted_at.isoformat() if j.posted_at else None, "url": j.url, "source_kind": j.source_kind,
                    "is_active": j.is_active, "salary_text": j.salary_text,
                    "first_seen_at": j.first_seen_at.isoformat() if j.first_seen_at else None}}


# ------------------------------------------------------------------ matches & job analysis
@router.get("/matches")
async def list_matches(page: int = 1, size: int = 20, min_score: float = 0, eligible_only: bool = False,
                       status: str | None = None, q: str | None = None, work_mode: str | None = None,
                       employment_type: str | None = None, sort: Literal["score", "recent"] = "score",
                       st: Student = Depends(current_student), db: AsyncSession = Depends(get_db)):
    conds = [JobMatch.student_id == st.id, JobMatch.overall >= min_score, Job.is_active.is_(True)]
    if eligible_only:
        conds.append(JobMatch.eligible.is_(True))
    conds.append(JobMatch.status == status if status else JobMatch.status != "dismissed")
    if q:
        conds.append(Job.title.ilike(f"%{q}%") | Job.company_name.ilike(f"%{q}%"))
    if work_mode:
        conds.append(Job.work_mode == work_mode)
    if employment_type:
        conds.append(Job.employment_type == employment_type)
    order = JobMatch.overall.desc() if sort == "score" else Job.first_seen_at.desc()
    qy = select(JobMatch).join(Job).where(and_(*conds)).order_by(order)
    acad = eligibility.effective_academics(st.academics, profile_to_dict(await get_profile(db, st.id)))
    return await paginate(db, qy, page, size, mapper=lambda m: match_out(m, acad))


@router.post("/matches/refresh")
async def refresh_matches(st: Student = Depends(current_student), db: AsyncSession = Depends(get_db)):
    rid = await orchestrator.enqueue(db, "job_rematch", {"student_id": st.id}, org_id=st.org_id, user_id=st.user_id,
                                     idempotency_key=f"rematch:{st.id}:{int(datetime.now(UTC).timestamp() // 30)}")
    return {"workflow_run_id": str(rid) if rid else None, "queued": bool(rid)}


class MatchStatus(BaseModel):
    status: Literal["new", "saved", "dismissed"]


@router.patch("/matches/{mid}")
async def set_match_status(mid: uuid.UUID, body: MatchStatus, st: Student = Depends(current_student), db: AsyncSession = Depends(get_db)):
    m = await db.get(JobMatch, mid)
    if not m or m.student_id != st.id:
        raise HTTPException(404, "Match not found")
    m.status = body.status
    return {"ok": True}


@router.get("/jobs/{job_id}")
async def job_detail(job_id: uuid.UUID, st: Student = Depends(current_student), db: AsyncSession = Depends(get_db)):
    j = await db.get(Job, job_id)
    if not j or (j.owner_org_id and not j.is_active):
        raise HTTPException(404, "Job not found")
    m = (await db.execute(select(JobMatch).where(JobMatch.student_id == st.id, JobMatch.job_id == job_id))).scalar_one_or_none()
    if m is None and j.analyzed_at:
        from app.agents.jobs import match_student

        await match_student(RunContext(db=db, org_id=st.org_id, user_id=st.user_id), student_id=st.id, job_ids=[job_id])
        m = (await db.execute(select(JobMatch).where(JobMatch.student_id == st.id, JobMatch.job_id == job_id))).scalar_one_or_none()
    ats_rec = (await db.execute(select(ATSAnalysis).where(ATSAnalysis.student_id == st.id, ATSAnalysis.job_id == job_id)
                                .order_by(ATSAnalysis.created_at.desc()).limit(1))).scalar_one_or_none()
    app = (await db.execute(select(Application).where(Application.student_id == st.id, Application.job_id == job_id))).scalar_one_or_none()
    versions = (await db.execute(select(ResumeVersion).where(ResumeVersion.student_id == st.id, ResumeVersion.job_id == job_id)
                                 .order_by(ResumeVersion.created_at.desc()))).scalars().all()
    acad = eligibility.effective_academics(st.academics, profile_to_dict(await get_profile(db, st.id)))
    return {"job": job_out(j), "match": match_out(m) if m else None, "ats": row(ats_rec) if ats_rec else None,
            "application": row(app) if app else None, "versions": rows(versions, exclude={"content"}), "ats_disclaimer": DISCLAIMER,
            "academic_eligibility": academic_check(j, acad), "closing_date": _closing(j)}


def _closing(j: Job) -> dict | None:
    if j.expires_at:
        return {"at": j.expires_at.isoformat(), "all_day": False, "source": "posting"}
    d = radar.find_deadline(j.description_text)
    return {"at": radar.end_of_day(d).isoformat(), "all_day": True, "source": "description"} if d else None


def job_out(j: Job) -> dict:
    req = j.requirement
    return {**row(j), "required_skills": [s.skill for s in j.skills if s.importance == "required"],
            "preferred_skills": [s.skill for s in j.skills if s.importance == "preferred"],
            "requirement": row(req) if req else None,
            "source_attribution": "Remotive" if j.source_kind == "remotive" else ("Arbeitnow" if j.source_kind == "arbeitnow" else None),
            # Computed on read (cheap regexes) so every job, old or new, is checked with the current rules.
            "scam_check": scam.assess_job(j)}


async def _run_agent(coro):
    try:
        return await coro
    except AgentDisabled as e:
        raise HTTPException(503, str(e))
    except ValueError as e:
        raise HTTPException(400, str(e))


@router.post("/jobs/{job_id}/ats")
async def ats_analyze(job_id: uuid.UUID, st: Student = Depends(current_student), db: AsyncSession = Depends(get_db)):
    res = await _run_agent(ats_apply.analyze(RunContext(db=db, org_id=st.org_id, user_id=st.user_id), student_id=st.id, job_id=job_id))
    rec = await db.get(ATSAnalysis, uuid.UUID(res["analysis_id"]))
    return {**row(rec), "disclaimer": DISCLAIMER}


@router.post("/jobs/{job_id}/optimize")
async def ats_optimize(job_id: uuid.UUID, st: Student = Depends(current_student), db: AsyncSession = Depends(get_db)):
    from app.api.routes.billing import check_credits

    await check_credits(db, st.org_id, 1)
    res = await _run_agent(ats_apply.optimize(RunContext(db=db, org_id=st.org_id, user_id=st.user_id), student_id=st.id, job_id=job_id))
    rec = await db.get(ATSAnalysis, uuid.UUID(res["analysis_id"]))
    v = await db.get(ResumeVersion, uuid.UUID(res["version_id"]))
    return {"analysis": row(rec), "version": row(v), "disclaimer": DISCLAIMER}


@router.get("/ats")
async def ats_history(st: Student = Depends(current_student), db: AsyncSession = Depends(get_db)):
    q = (select(ATSAnalysis, Job.title, Job.company_name).join(Job, Job.id == ATSAnalysis.job_id)
         .where(ATSAnalysis.student_id == st.id).order_by(ATSAnalysis.created_at.desc()).limit(100))
    return [{**row(a), "job_title": t, "company_name": c} for a, t, c in (await db.execute(q)).all()]


# ------------------------------------------------------------------ resume versions
@router.get("/versions")
async def list_versions(st: Student = Depends(current_student), db: AsyncSession = Depends(get_db)):
    vs = (await db.execute(select(ResumeVersion).where(ResumeVersion.student_id == st.id).order_by(ResumeVersion.created_at.desc()))).scalars().all()
    return rows(vs, exclude={"content"})


@router.get("/versions/{vid}")
async def get_version(vid: uuid.UUID, st: Student = Depends(current_student), db: AsyncSession = Depends(get_db)):
    v = await db.get(ResumeVersion, vid)
    if not v or v.student_id != st.id:
        raise HTTPException(404, "Version not found")
    a = (await db.execute(select(ATSAnalysis).where(ATSAnalysis.resume_version_id == vid))).scalar_one_or_none()
    return {"version": row(v), "analysis": row(a) if a else None, "disclaimer": DISCLAIMER}


@router.get("/versions/{vid}/download")
async def download_version(vid: uuid.UUID, fmt: Literal["pdf", "docx"] = "pdf", st: Student = Depends(current_student),
                           db: AsyncSession = Depends(get_db)):
    v = await db.get(ResumeVersion, vid)
    if not v or v.student_id != st.id:
        raise HTTPException(404, "Version not found")
    key = v.pdf_key if fmt == "pdf" else v.docx_key
    mime = "application/pdf" if fmt == "pdf" else documents.DOCX_MIME
    name = "".join(ch if ch.isalnum() else "_" for ch in v.title)[:60]
    return Response(storage.get(key), media_type=mime, headers={"Content-Disposition": f'attachment; filename="{name}_v{v.version_no}.{fmt}"'})


# ------------------------------------------------------------------ applications
class ApplyIn(BaseModel):
    job_id: uuid.UUID


@router.post("/applications")
async def start_application(body: ApplyIn, st: Student = Depends(current_student), db: AsyncSession = Depends(get_db)):
    j = await db.get(Job, body.job_id)
    if not j or not j.is_active:
        raise HTTPException(404, "Job not found or no longer active")
    if not await get_profile(db, st.id):
        raise HTTPException(400, "Upload a resume first")
    rid = await orchestrator.enqueue(db, "student_application", {"student_id": st.id, "job_id": j.id}, org_id=st.org_id,
                                     user_id=st.user_id, subject_type="job", subject_id=j.id,
                                     idempotency_key=f"apply:{st.id}:{j.id}:{int(datetime.now(UTC).timestamp() // 300)}")
    return {"workflow_run_id": str(rid) if rid else None, "queued": bool(rid)}


@router.get("/applications")
async def list_applications(status: str | None = None, st: Student = Depends(current_student), db: AsyncSession = Depends(get_db)):
    q = select(Application).where(Application.student_id == st.id)
    if status:
        q = q.where(Application.status == status)
    apps = (await db.execute(q.order_by(Application.updated_at.desc()))).scalars().all()
    return [{**row(a), "job": {"id": str(a.job.id), "title": a.job.title, "company_name": a.job.company_name,
                               "location": a.job.location, "url": a.job.url, "apply_url": a.job.apply_url}} for a in apps]


async def _own_app(db, st, aid) -> Application:
    a = await db.get(Application, aid)
    if not a or a.student_id != st.id:
        raise HTTPException(404, "Application not found")
    return a


@router.get("/applications/{aid}")
async def get_application(aid: uuid.UUID, st: Student = Depends(current_student), db: AsyncSession = Depends(get_db)):
    a = await _own_app(db, st, aid)
    hist = (await db.execute(select(ApplicationHistory).where(ApplicationHistory.application_id == aid).order_by(ApplicationHistory.at))).scalars().all()
    v = await db.get(ResumeVersion, a.resume_version_id) if a.resume_version_id else None
    run = (await db.execute(select(WorkflowRun).where(WorkflowRun.workflow == "student_application",
                                                      WorkflowRun.context["application_id"].astext == str(aid))
                            .order_by(WorkflowRun.created_at.desc()).limit(1))).scalar_one_or_none()
    ivs = (await db.execute(select(Interview).where(Interview.application_id == aid).order_by(Interview.scheduled_at))).scalars().all()
    return {**row(a), "job": job_out(a.job), "history": rows(hist), "resume_version": row(v, exclude={"content"}) if v else None,
            "workflow": row(run) if run else None, "interviews": rows(ivs)}


class AppEdit(BaseModel):
    cover_letter: str | None = Field(default=None, max_length=10000)
    answers: list[dict] | None = None
    notes: str | None = Field(default=None, max_length=5000)
    deadline: datetime | None = None


@router.patch("/applications/{aid}")
async def edit_application(aid: uuid.UUID, body: AppEdit, st: Student = Depends(current_student), db: AsyncSession = Depends(get_db)):
    a = await _own_app(db, st, aid)
    data = body.model_dump(exclude_unset=True)
    if "answers" in data and data["answers"] is not None:
        data["answers"] = _merge_answers(a.answers or [], data["answers"])
    for k, v in data.items():
        setattr(a, k, v)
    return row(a)


def _merge_answers(current: list[dict], edited: list[dict]) -> list[dict]:
    """Students change answer text only; the form's questions, types, options and required flags stay as read."""
    if not current or len(current) != len(edited):
        return [{"question": str(e.get("question", ""))[:500], "answer": str(e.get("answer") or "")[:5000],
                 "source": "you" if str(e.get("answer") or "").strip() else e.get("source")} for e in edited]
    out = []
    for cur, e in zip(current, edited, strict=True):
        new = str(e.get("answer") or "")[:5000]
        changed = new != (cur.get("answer") or "")
        out.append({**cur, "answer": new, "source": "you" if changed and new.strip() else cur.get("source")})
    return out


@router.post("/applications/{aid}/approve")
async def approve_application(aid: uuid.UUID, request: Request, st: Student = Depends(current_student), db: AsyncSession = Depends(get_db)):
    a = await _own_app(db, st, aid)
    if a.approval_status != "pending":
        raise HTTPException(400, f"Application is not awaiting approval (status: {a.approval_status})")
    todo = apply_forms.unanswered_required(a.answers or [])
    if todo:
        raise HTTPException(400, "Answer the employer's required questions first: " + "; ".join(q[:80] for q in todo[:5]))
    a.approval_status, a.approved_at = "approved", datetime.now(UTC)
    await audit(db, "application.approved", actor_user_id=st.user_id, org_id=st.org_id, target_type="application", target_id=aid,
                ip=request.client.host if request.client else None)
    runs = (await db.execute(select(WorkflowRun).where(WorkflowRun.status == "waiting_approval",
                                                       WorkflowRun.approval_request["application_id"].astext == str(aid)))).scalars().all()
    for r in runs:
        await orchestrator.resume_after_approval(db, r.id)
    return {"ok": True, "resumed_workflows": len(runs)}


@router.post("/applications/{aid}/decline")
async def decline_application(aid: uuid.UUID, st: Student = Depends(current_student), db: AsyncSession = Depends(get_db)):
    a = await _own_app(db, st, aid)
    a.approval_status = "declined"
    await ats_apply.set_status(db, a, "withdrawn", user_id=st.user_id, note="Declined by student")
    for r in (await db.execute(select(WorkflowRun).where(WorkflowRun.status == "waiting_approval",
                                                         WorkflowRun.approval_request["application_id"].astext == str(aid)))).scalars():
        await orchestrator.resume_after_approval(db, r.id)
    return {"ok": True}


class SubmittedIn(BaseModel):
    confirmation_ref: str | None = Field(default=None, max_length=300)
    note: str | None = None


@router.post("/applications/{aid}/submitted")
async def mark_submitted(aid: uuid.UUID, body: SubmittedIn, st: Student = Depends(current_student), db: AsyncSession = Depends(get_db)):
    """The student confirms they submitted on the employer's site (guided manual submission)."""
    a = await _own_app(db, st, aid)
    if a.approval_status != "approved":
        raise HTTPException(400, "Approve the prepared application first")
    a.submitted_at = datetime.now(UTC)
    a.confirmation_ref = body.confirmation_ref
    await ats_apply.set_status(db, a, "applied", user_id=st.user_id,
                               note=("Submitted by student on employer site" + (f"; ref {body.confirmation_ref}" if body.confirmation_ref else "")))
    await audit(db, "application.submitted", actor_user_id=st.user_id, org_id=st.org_id, target_type="application", target_id=aid)
    return row(a)


class StageIn(BaseModel):
    status: Literal["under_review", "shortlisted", "interview_scheduled", "selected", "rejected", "offer_received", "joined", "withdrawn"]
    note: str | None = None


@router.post("/applications/{aid}/stage")
async def update_stage(aid: uuid.UUID, body: StageIn, st: Student = Depends(current_student), db: AsyncSession = Depends(get_db)):
    a = await _own_app(db, st, aid)
    if a.status not in ("applied", "under_review", "shortlisted", "interview_scheduled", "selected", "offer_received", "rejected") and body.status != "withdrawn":
        raise HTTPException(400, "Mark the application as submitted first")
    await ats_apply.set_status(db, a, body.status, user_id=st.user_id, note=body.note)
    if body.status == "joined":
        st.placement_status = "placed"
    return row(a)


class InterviewIn(BaseModel):
    title: str = Field(max_length=300)
    scheduled_at: datetime
    duration_minutes: int = 60
    mode: Literal["online", "onsite", "phone"] = "online"
    location: str | None = Field(default=None, max_length=500)
    round_name: str | None = None
    notes: str | None = None


@router.post("/applications/{aid}/interviews")
async def add_interview(aid: uuid.UUID, body: InterviewIn, st: Student = Depends(current_student), db: AsyncSession = Depends(get_db)):
    a = await _own_app(db, st, aid)
    iv = Interview(student_id=st.id, application_id=a.id, company_id=a.job.company_id, **body.model_dump())
    db.add(iv)
    await ats_apply.set_status(db, a, "interview_scheduled", user_id=st.user_id, note=f"Interview: {body.title}")
    await db.flush()
    return row(iv)


@router.get("/interviews")
async def my_interviews(st: Student = Depends(current_student), db: AsyncSession = Depends(get_db)):
    ivs = (await db.execute(select(Interview).where(Interview.student_id == st.id).order_by(Interview.scheduled_at.desc()))).scalars().all()
    app_ids = {iv.application_id for iv in ivs if iv.application_id}
    apps = {a.id: a for a in (await db.execute(select(Application).where(Application.id.in_(app_ids)))).scalars()} if app_ids else {}
    out = []
    for iv in ivs:
        a = apps.get(iv.application_id)
        out.append({**row(iv), "job_title": a.job.title if a else None, "company_name": a.job.company_name if a else None})
    return out


# ------------------------------------------------------------------ monitoring & consent
class MonitorIn(BaseModel):
    enabled: bool = True
    frequency_minutes: int = Field(default=60, ge=15, le=10080)
    min_match_score: int = Field(default=60, ge=0, le=100)


@router.get("/monitor")
async def get_monitor(st: Student = Depends(current_student), db: AsyncSession = Depends(get_db)):
    m = (await db.execute(select(JobMonitor).where(JobMonitor.student_id == st.id))).scalar_one_or_none()
    return row(m) if m else None


@router.put("/monitor")
async def set_monitor(body: MonitorIn, st: Student = Depends(current_student), db: AsyncSession = Depends(get_db)):
    m = (await db.execute(select(JobMonitor).where(JobMonitor.student_id == st.id))).scalar_one_or_none()
    if m is None:
        m = JobMonitor(student_id=st.id)
        db.add(m)
    m.enabled, m.frequency_minutes, m.min_match_score = body.enabled, body.frequency_minutes, body.min_match_score
    m.next_run_at = datetime.now(UTC)
    await db.flush()
    return row(m)


@router.post("/monitor/run")
async def run_monitor_now(st: Student = Depends(current_student), db: AsyncSession = Depends(get_db)):
    rid = await orchestrator.enqueue(db, "job_monitor", {"student_id": st.id}, org_id=st.org_id, user_id=st.user_id,
                                     idempotency_key=f"monnow:{st.id}:{int(datetime.now(UTC).timestamp() // 60)}")
    return {"queued": bool(rid)}


@router.get("/consents")
async def list_consents(st: Student = Depends(current_student), db: AsyncSession = Depends(get_db)):
    from app.models import Company, HiringRequirement

    cs = (await db.execute(select(StudentConsent).where(StudentConsent.student_id == st.id).order_by(StudentConsent.created_at.desc()))).scalars().all()
    out = []
    for c in cs:
        org = await db.get(Organization, c.grantee_org_id) if c.grantee_org_id else None
        comp = await db.get(Company, c.company_id) if c.company_id else None
        req = await db.get(HiringRequirement, c.requirement_id) if c.requirement_id else None
        out.append({**row(c), "grantee_name": org.name if org else None, "company_name": comp.name if comp else None,
                    "requirement_title": req.title if req else None})
    return out


class ConsentDecision(BaseModel):
    decision: Literal["granted", "denied", "revoked"]


@router.post("/consents/{cid}")
async def decide_consent(cid: uuid.UUID, body: ConsentDecision, request: Request, st: Student = Depends(current_student),
                         db: AsyncSession = Depends(get_db)):
    c = await db.get(StudentConsent, cid)
    if not c or c.student_id != st.id:
        raise HTTPException(404, "Consent request not found")
    if body.decision == "revoked" and c.status != "granted":
        raise HTTPException(400, "Only granted consent can be revoked")
    c.status, c.decided_at = body.decision, datetime.now(UTC)
    if c.scope == "agency_management":
        st.agency_org_id = c.grantee_org_id if body.decision == "granted" else (None if st.agency_org_id == c.grantee_org_id else st.agency_org_id)
    if c.scope == "share_with_employer" and c.requirement_id:
        from app.models import CandidateShortlist

        sl = (await db.execute(select(CandidateShortlist).where(CandidateShortlist.requirement_id == c.requirement_id,
                                                                CandidateShortlist.student_id == st.id))).scalar_one_or_none()
        if sl:
            sl.status = {"granted": "consent_granted", "denied": "withdrawn", "revoked": "withdrawn"}[body.decision]
    await audit(db, f"consent.{body.decision}", actor_user_id=st.user_id, org_id=st.org_id, target_type="consent", target_id=cid,
                scope=c.scope, grantee=str(c.grantee_org_id), ip=request.client.host if request.client else None)
    return row(c)


# ------------------------------------------------------------------ career & interview prep
@router.post("/career/report")
async def make_career_report(st: Student = Depends(current_student), db: AsyncSession = Depends(get_db)):
    res = await _run_agent(career.career_report(RunContext(db=db, org_id=st.org_id, user_id=st.user_id), student_id=st.id))
    return row(await db.get(CareerReport, uuid.UUID(res["report_id"])))


@router.get("/career/report")
async def latest_career_report(st: Student = Depends(current_student), db: AsyncSession = Depends(get_db)):
    r = (await db.execute(select(CareerReport).where(CareerReport.student_id == st.id).order_by(CareerReport.created_at.desc()).limit(1))).scalar_one_or_none()
    return row(r) if r else None


class SessionIn(BaseModel):
    job_id: uuid.UUID | None = None


@router.post("/interview-prep")
async def new_session(body: SessionIn, st: Student = Depends(current_student), db: AsyncSession = Depends(get_db)):
    res = await _run_agent(career.create_session(RunContext(db=db, org_id=st.org_id, user_id=st.user_id), student_id=st.id, job_id=body.job_id))
    return row(await db.get(InterviewPrepSession, uuid.UUID(res["session_id"])))


@router.get("/interview-prep")
async def list_sessions(st: Student = Depends(current_student), db: AsyncSession = Depends(get_db)):
    ss = (await db.execute(select(InterviewPrepSession).where(InterviewPrepSession.student_id == st.id)
                           .order_by(InterviewPrepSession.created_at.desc()))).scalars().all()
    return rows(ss, exclude={"answers"})


@router.get("/interview-prep/{sid}")
async def get_session(sid: uuid.UUID, st: Student = Depends(current_student), db: AsyncSession = Depends(get_db)):
    s = await db.get(InterviewPrepSession, sid)
    if not s or s.student_id != st.id:
        raise HTTPException(404, "Session not found")
    return row(s)


class AnswerIn(BaseModel):
    question_id: str
    answer: str = Field(min_length=1, max_length=8000)


@router.post("/interview-prep/{sid}/answer")
async def answer(sid: uuid.UUID, body: AnswerIn, st: Student = Depends(current_student), db: AsyncSession = Depends(get_db)):
    s = await db.get(InterviewPrepSession, sid)
    if not s or s.student_id != st.id:
        raise HTTPException(404, "Session not found")
    return await _run_agent(career.evaluate_answer(RunContext(db=db, org_id=st.org_id, user_id=st.user_id), session_id=sid,
                                                   question_id=body.question_id, answer=body.answer))


@router.get("/workflows")
async def my_workflows(p: Principal = Depends(get_principal), db: AsyncSession = Depends(get_db),
                       limit: int = Query(20, le=100)):
    ws = (await db.execute(select(WorkflowRun).where(WorkflowRun.user_id == p.id).order_by(WorkflowRun.created_at.desc()).limit(limit))).scalars().all()
    return rows(ws)


@router.get("/workflows/{wid}")
async def workflow_status(wid: uuid.UUID, p: Principal = Depends(get_principal), db: AsyncSession = Depends(get_db)):
    w = await db.get(WorkflowRun, wid)
    if not w or w.user_id != p.id:
        raise HTTPException(404, "Workflow not found")
    return row(w)
