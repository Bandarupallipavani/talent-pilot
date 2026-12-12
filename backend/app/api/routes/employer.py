import uuid
from datetime import UTC, datetime
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.agents.base import RunContext
from app.agents.jobs import analyze_jobs
from app.agents.profile_io import get_profile, profile_to_dict
from app.agents.recruiting import candidate_brief, consent_granted, extract_requirement
from app.api.common import get_or_404, row, rows
from app.api.routes.evidence import shared_for_employer
from app.api.routes.student import job_out
from app.core.db import get_db
from app.core.deps import Principal, require_role
from app.models import (
    CandidateShortlist,
    Company,
    Employer,
    HiringRequirement,
    Interview,
    Job,
    Organization,
    Student,
    User,
)
from app.services import skills_taxonomy as tax
from app.services.events import audit, notify
from app.services.text import employment_type as infer_type
from app.services.text import sha256

router = APIRouter(prefix="/employer", tags=["employer"])
Emp = Depends(require_role("employer"))


async def _employer(db, p) -> tuple[Employer, Company]:
    e = (await db.execute(select(Employer).where(Employer.org_id == p.org_id))).scalar_one_or_none()
    if not e:
        raise HTTPException(404, "Employer profile not found")
    c = await db.get(Company, e.company_id) if e.company_id else None
    return e, c


@router.get("/profile")
async def profile(p: Principal = Emp, db: AsyncSession = Depends(get_db)):
    e, c = await _employer(db, p)
    org = await db.get(Organization, p.org_id)
    return {"employer": row(e), "company": row(c) if c else None, "organization": row(org)}


class ProfileIn(BaseModel):
    company_name: str | None = Field(default=None, max_length=200)
    website: str | None = None
    industry: str | None = None
    size: str | None = None
    description: str | None = Field(default=None, max_length=5000)
    location: str | None = None
    company_type: Literal["startup", "mnc", "sme", "unknown"] | None = None


@router.patch("/profile")
async def update_profile(body: ProfileIn, p: Principal = Emp, db: AsyncSession = Depends(get_db)):
    e, c = await _employer(db, p)
    if body.company_name:
        c.name = body.company_name
        (await db.get(Organization, p.org_id)).name = body.company_name
    for k in ("industry", "size", "description"):
        if getattr(body, k) is not None:
            setattr(e, k, getattr(body, k))
    if body.website is not None:
        c.careers_url = body.website
    if body.location is not None:
        c.location = body.location
    if body.industry is not None:
        c.industry = body.industry
    if body.company_type:
        c.company_type = body.company_type
    return {"employer": row(e), "company": row(c)}


@router.get("/dashboard")
async def dashboard(p: Principal = Emp, db: AsyncSession = Depends(get_db)):
    jobs = (await db.execute(select(func.count()).select_from(Job).where(Job.owner_org_id == p.org_id, Job.is_active.is_(True)))).scalar_one()
    reqs = dict((await db.execute(select(HiringRequirement.status, func.count()).where(HiringRequirement.org_id == p.org_id)
                                  .group_by(HiringRequirement.status))).all())
    all_reqs = (await db.execute(select(HiringRequirement).where(HiringRequirement.org_id == p.org_id))).scalars().all()
    recs: dict[str, int] = {}
    for sl in await _visible_shortlists(db, list(all_reqs)):
        recs[sl.status] = recs.get(sl.status, 0) + 1
    ivs = (await db.execute(select(Interview).where(Interview.org_id == p.org_id, Interview.scheduled_at >= func.now())
                            .order_by(Interview.scheduled_at).limit(10))).scalars().all()
    return {"active_jobs": jobs, "requirements": reqs, "recommendations": recs,
            "candidates_received": sum(recs.values()), "upcoming_interviews": rows(ivs)}


# ------------------------------------------------------------------ job postings
class JobIn(BaseModel):
    title: str = Field(min_length=2, max_length=300)
    description: str = Field(min_length=30, max_length=60000)
    location: str | None = None
    work_mode: Literal["remote", "hybrid", "onsite"] = "onsite"
    employment_type: Literal["full_time", "part_time", "internship", "contract"] | None = None
    salary_min: float | None = None
    salary_max: float | None = None
    salary_currency: str | None = "INR"
    apply_url: str | None = None
    department: str | None = None
    is_active: bool = True


@router.get("/jobs")
async def my_jobs(p: Principal = Emp, db: AsyncSession = Depends(get_db)):
    js = (await db.execute(select(Job).where(Job.owner_org_id == p.org_id).order_by(Job.created_at.desc()))).scalars().all()
    return [job_out(j) for j in js]


@router.post("/jobs")
async def post_job(body: JobIn, p: Principal = Emp, db: AsyncSession = Depends(get_db)):
    e, c = await _employer(db, p)
    now = datetime.now(UTC)
    jid = uuid.uuid4()
    j = Job(id=jid, source_kind="employer", external_id=str(jid), company_id=c.id, company_name=c.name, owner_org_id=p.org_id,
            title=body.title, department=body.department, location=body.location, work_mode=body.work_mode,
            employment_type=body.employment_type or infer_type(body.title, body.description),
            salary_min=body.salary_min, salary_max=body.salary_max, salary_currency=body.salary_currency,
            description_text=body.description, url=body.apply_url or f"/jobs/{jid}", apply_url=body.apply_url,
            apply_method="external_manual", posted_at=now, first_seen_at=now, last_seen_at=now, is_active=body.is_active,
            content_hash=sha256(f"{c.name}|{body.title}|{body.location}".lower()))
    db.add(j)
    await db.flush()
    await analyze_jobs(RunContext(db=db, org_id=p.org_id, user_id=p.id), job_ids=[j.id])
    await db.refresh(j)
    await audit(db, "employer.job_posted", actor_user_id=p.id, org_id=p.org_id, target_type="job", target_id=j.id)
    return job_out(j)


@router.patch("/jobs/{jid}")
async def update_job(jid: uuid.UUID, body: JobIn, p: Principal = Emp, db: AsyncSession = Depends(get_db)):
    j = await get_or_404(db, Job, jid, org_id=p.org_id, org_field="owner_org_id")
    j.title, j.description_text, j.location, j.work_mode = body.title, body.description, body.location, body.work_mode
    j.employment_type = body.employment_type or j.employment_type
    j.salary_min, j.salary_max, j.salary_currency, j.apply_url = body.salary_min, body.salary_max, body.salary_currency, body.apply_url
    j.department, j.is_active, j.last_seen_at = body.department, body.is_active, datetime.now(UTC)
    if not body.is_active:
        j.expires_at = datetime.now(UTC)
    await analyze_jobs(RunContext(db=db, org_id=p.org_id, user_id=p.id), job_ids=[j.id])
    await db.refresh(j)
    return job_out(j)


# ------------------------------------------------------------------ requirements
class ReqIn(BaseModel):
    title: str = Field(min_length=2, max_length=300)
    raw_text: str = ""
    job_id: uuid.UUID | None = None
    required_skills: list[str] = []
    preferred_skills: list[str] = []
    min_degree: Literal["diploma", "bachelor", "master", "phd"] | None = None
    fields_of_study: list[str] = []
    min_experience_years: float | None = None
    max_experience_years: float | None = None
    certifications: list[str] = []
    locations: list[str] = []
    work_mode: Literal["remote", "hybrid", "onsite"] | None = None
    openings: int = 1
    salary_text: str | None = None
    status: Literal["draft", "open", "on_hold", "filled", "closed"] = "open"
    deadline: datetime | None = None


@router.post("/requirements/extract")
async def extract(body: dict, p: Principal = Emp):
    return extract_requirement(str(body.get("title", ""))[:300], str(body.get("text", ""))[:60000])


@router.get("/requirements")
async def list_reqs(p: Principal = Emp, db: AsyncSession = Depends(get_db)):
    rs = (await db.execute(select(HiringRequirement).where(HiringRequirement.org_id == p.org_id).order_by(HiringRequirement.created_at.desc()))).scalars().all()
    out = []
    for r in rs:
        agency = await db.get(Organization, r.shared_with_org_id) if r.shared_with_org_id else None
        n = len(await _visible_shortlists(db, [r]))
        out.append({**row(r, exclude={"raw_text"}), "shared_with": agency.name if agency else None, "candidates": n})
    return out


@router.get("/requirements/{rid}")
async def get_req(rid: uuid.UUID, p: Principal = Emp, db: AsyncSession = Depends(get_db)):
    r = await get_or_404(db, HiringRequirement, rid, org_id=p.org_id)
    agency = await db.get(Organization, r.shared_with_org_id) if r.shared_with_org_id else None
    return {**row(r), "shared_with": {"id": str(agency.id), "name": agency.name} if agency else None}


@router.post("/requirements")
async def create_req(body: ReqIn, p: Principal = Emp, db: AsyncSession = Depends(get_db)):
    e, c = await _employer(db, p)
    if body.job_id:
        await get_or_404(db, Job, body.job_id, org_id=p.org_id, org_field="owner_org_id")
    data = body.model_dump()
    if body.raw_text and not (body.required_skills or body.preferred_skills):
        for k, v in extract_requirement(body.title, body.raw_text).items():
            if k in data and not data.get(k):
                data[k] = v
    data["required_skills"] = [tax.normalize_skill(s) for s in data["required_skills"]]
    data["preferred_skills"] = [tax.normalize_skill(s) for s in data["preferred_skills"]]
    r = HiringRequirement(org_id=p.org_id, company_id=c.id, created_by=p.id, source="employer_portal", **data)
    db.add(r)
    await db.flush()
    return row(r)


@router.patch("/requirements/{rid}")
async def update_req(rid: uuid.UUID, body: ReqIn, p: Principal = Emp, db: AsyncSession = Depends(get_db)):
    r = await get_or_404(db, HiringRequirement, rid, org_id=p.org_id)
    for k, v in body.model_dump().items():
        if k in ("required_skills", "preferred_skills"):
            v = [tax.normalize_skill(s) for s in v]
        setattr(r, k, v)
    return row(r)


@router.get("/agencies")
async def agencies(q: str | None = None, p: Principal = Emp, db: AsyncSession = Depends(get_db)):
    qy = select(Organization).where(Organization.kind == "agency", Organization.is_active.is_(True))
    if q:
        qy = qy.where(Organization.name.ilike(f"%{q}%"))
    return [{"id": str(o.id), "name": o.name, "website": o.website} for o in (await db.execute(qy.order_by(Organization.name).limit(50))).scalars()]


class ShareIn(BaseModel):
    agency_org_id: uuid.UUID | None


@router.post("/requirements/{rid}/share")
async def share_with_agency(rid: uuid.UUID, body: ShareIn, p: Principal = Emp, db: AsyncSession = Depends(get_db)):
    r = await get_or_404(db, HiringRequirement, rid, org_id=p.org_id)
    if body.agency_org_id:
        ag = await db.get(Organization, body.agency_org_id)
        if not ag or ag.kind != "agency":
            raise HTTPException(404, "Agency not found")
        r.shared_with_org_id = ag.id
        for u in (await db.execute(select(User).where(User.org_id == ag.id, User.is_active.is_(True)))).scalars():
            await notify(db, u.id, "hr", f"New hiring requirement from {(await db.get(Organization, p.org_id)).name}",
                         r.title, data={"requirement_id": str(r.id), "link": f"/agency/requirements/{r.id}"}, priority="high",
                         dedupe_key=f"share:{r.id}:{ag.id}:{u.id}")
    else:
        r.shared_with_org_id = None
    await audit(db, "employer.requirement_shared", actor_user_id=p.id, org_id=p.org_id, target_type="requirement", target_id=rid,
                agency=str(body.agency_org_id))
    return row(r)


SHARED_STATES = ["sent_to_employer", "employer_review", "interview", "selected", "rejected", "placed"]


async def _visible_shortlists(db, reqs: list[HiringRequirement]) -> list[CandidateShortlist]:
    """Shortlists an employer may see: shared with them and still covered by the student's consent."""
    by_id = {r.id: r for r in reqs}
    if not by_id:
        return []
    sls = (await db.execute(select(CandidateShortlist).where(CandidateShortlist.requirement_id.in_(by_id),
                                                             CandidateShortlist.status.in_(SHARED_STATES))
                            .order_by(CandidateShortlist.score.desc()))).scalars().all()
    out = []
    for sl in sls:
        r = by_id[sl.requirement_id]
        if await consent_granted(db, sl.student_id, sl.org_id, r.id, r.company_id):
            out.append(sl)
    return out


@router.get("/requirements/{rid}/candidates")
async def candidates(rid: uuid.UUID, p: Principal = Emp, db: AsyncSession = Depends(get_db)):
    """Only candidates an agency explicitly shared (with the student's consent) are visible to the employer."""
    r = await get_or_404(db, HiringRequirement, rid, org_id=p.org_id)
    out = []
    for sl in await _visible_shortlists(db, [r]):  # consent revoked after sharing => hidden
        prof = await get_profile(db, sl.student_id)
        pd = profile_to_dict(prof)
        agency = await db.get(Organization, sl.org_id)
        out.append({"shortlist_id": str(sl.id), "status": sl.status, "score": sl.score, "eligible": sl.eligible,
                    "explanation": sl.explanation, "breakdown": sl.breakdown, "agency": agency.name,
                    "employer_feedback": sl.employer_feedback, "brief": candidate_brief(pd, sl),
                    "profile": {"full_name": pd.get("full_name"), "headline": pd.get("headline"), "skills": [s["skill"] for s in pd["skills"]],
                                "education": pd["education"], "experience": [{k: e[k] for k in ("title", "company", "kind", "start", "end", "months")} for e in pd["experience"]],
                                "projects": [{"name": x["name"], "technologies": x["technologies"]} for x in pd["projects"]],
                                "certifications": pd["certifications"]},
                    # Signed InterviewForge results the student chose to share (consent checked above).
                    "skill_evidence": await shared_for_employer(db, sl.student_id)})
    return out


async def _shared_candidate(db, p, sid) -> tuple[CandidateShortlist, HiringRequirement]:
    """A candidate the employer may act on: shared with them and the student's consent still active."""
    sl = await db.get(CandidateShortlist, sid)
    r = await db.get(HiringRequirement, sl.requirement_id) if sl else None
    if not sl or not r or r.org_id != p.org_id or sl.status not in SHARED_STATES:
        raise HTTPException(404, "Candidate not found")
    if not await consent_granted(db, sl.student_id, sl.org_id, r.id, r.company_id):
        raise HTTPException(404, "Candidate not found")  # consent revoked: the employer must not learn more
    return sl, r


class DecisionIn(BaseModel):
    status: Literal["employer_review", "interview", "selected", "rejected"]
    feedback: str | None = None


@router.post("/candidates/{sid}/decision")
async def decision(sid: uuid.UUID, body: DecisionIn, p: Principal = Emp, db: AsyncSession = Depends(get_db)):
    sl, r = await _shared_candidate(db, p, sid)
    sl.status = body.status
    if body.feedback is not None:
        sl.employer_feedback = body.feedback
    for u in (await db.execute(select(User).where(User.org_id == sl.org_id, User.is_active.is_(True)))).scalars():
        await notify(db, u.id, "hr", f"Employer update on {r.title}: {body.status.replace('_', ' ')}", body.feedback or "",
                     data={"requirement_id": str(r.id), "link": f"/agency/requirements/{r.id}"})
    await audit(db, "employer.candidate_decision", actor_user_id=p.id, org_id=p.org_id, target_type="shortlist", target_id=sid, status=body.status)
    return {"ok": True}


class EmpInterviewIn(BaseModel):
    shortlist_id: uuid.UUID
    title: str
    scheduled_at: datetime
    duration_minutes: int = 60
    mode: Literal["online", "onsite", "phone"] = "online"
    location: str | None = None
    round_name: str | None = None
    notes: str | None = None


@router.post("/interviews")
async def schedule(body: EmpInterviewIn, p: Principal = Emp, db: AsyncSession = Depends(get_db)):
    sl, r = await _shared_candidate(db, p, body.shortlist_id)
    iv = Interview(student_id=sl.student_id, shortlist_id=sl.id, company_id=r.company_id, org_id=p.org_id,
                   **body.model_dump(exclude={"shortlist_id"}))
    db.add(iv)
    sl.status = "interview"
    await db.flush()
    st = await db.get(Student, sl.student_id)
    await notify(db, st.user_id, "interview", f"Interview scheduled: {body.title}",
                 f"{body.scheduled_at:%a %d %b %Y, %H:%M} UTC · {body.mode}",
                 data={"interview_id": str(iv.id), "link": "/student/interviews"}, priority="high")
    for u in (await db.execute(select(User).where(User.org_id == sl.org_id))).scalars():
        await notify(db, u.id, "interview", f"Employer scheduled an interview: {body.title}", f"{body.scheduled_at:%d %b %Y %H:%M} UTC")
    return row(iv)


@router.get("/interviews")
async def list_interviews(p: Principal = Emp, db: AsyncSession = Depends(get_db)):
    ivs = (await db.execute(select(Interview).where(Interview.org_id == p.org_id).order_by(Interview.scheduled_at.desc()))).scalars().all()
    out = []
    for iv in ivs:
        # The interview is the employer's own record, but who it is with stays private once the student's consent lapses.
        sl = await db.get(CandidateShortlist, iv.shortlist_id) if iv.shortlist_id else None
        r = await db.get(HiringRequirement, sl.requirement_id) if sl else None
        shared = bool(sl and r and r.org_id == p.org_id
                      and await consent_granted(db, sl.student_id, sl.org_id, r.id, r.company_id))
        prof = await get_profile(db, iv.student_id) if shared else None
        out.append({**row(iv), "student_id": str(iv.student_id) if shared else None,
                    "candidate_name": prof.full_name if prof else None, "consent_active": shared})
    return out


class IvPatch(BaseModel):
    status: Literal["scheduled", "completed", "cancelled", "no_show"] | None = None
    outcome: str | None = None
    notes: str | None = None


@router.patch("/interviews/{iid}")
async def patch_interview(iid: uuid.UUID, body: IvPatch, p: Principal = Emp, db: AsyncSession = Depends(get_db)):
    iv = await get_or_404(db, Interview, iid, org_id=p.org_id)
    for k, v in body.model_dump(exclude_unset=True).items():
        setattr(iv, k, v)
    return row(iv)


@router.get("/history")
async def history(p: Principal = Emp, db: AsyncSession = Depends(get_db)):
    from app.models import AuditLog

    logs = (await db.execute(select(AuditLog).where(AuditLog.org_id == p.org_id).order_by(AuditLog.at.desc()).limit(200))).scalars().all()
    return rows(logs)
