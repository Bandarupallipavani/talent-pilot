import re
import uuid
from datetime import UTC, datetime, timedelta
from typing import Literal

from fastapi import APIRouter, Depends, File, HTTPException, Query, UploadFile
from pydantic import BaseModel, EmailStr, Field
from sqlalchemy import and_, func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.agents import orchestrator, recruiting
from app.agents.base import AgentDisabled, RunContext
from app.agents.profile_io import get_profile, profile_to_dict
from app.api.common import csv_response, get_or_404, paginate, row, rows
from app.api.routes.auth import make_invite
from app.core.config import settings
from app.core.db import get_db
from app.core.deps import Principal, agency_student, require_role
from app.models import (
    AgencyMember,
    Application,
    CandidateProfile,
    CandidateShortlist,
    Company,
    EmailDraft,
    EmailMessage,
    HiringRequirement,
    HRContact,
    Interview,
    JobMonitor,
    Organization,
    Resume,
    Student,
    StudentConsent,
    StudentSkill,
    User,
)
from app.services import documents, embeddings, mailer, storage
from app.services import skills_taxonomy as tax
from app.services.events import audit, notify
from app.services.text import sha256

router = APIRouter(prefix="/agency", tags=["agency"])
Agency = Depends(require_role("agency_admin", "recruiter"))
AgencyAdmin = Depends(require_role("agency_admin"))


# ------------------------------------------------------------------ dashboard / analytics
@router.get("/dashboard")
async def dashboard(p: Principal = Agency, db: AsyncSession = Depends(get_db)):
    org = p.org_id
    n_students = (await db.execute(select(func.count()).select_from(Student).where(Student.agency_org_id == org))).scalar_one()
    placed = (await db.execute(select(func.count()).select_from(Student).where(Student.agency_org_id == org, Student.placement_status == "placed"))).scalar_one()
    reqs = dict((await db.execute(select(HiringRequirement.status, func.count()).where(
        or_(HiringRequirement.org_id == org, HiringRequirement.shared_with_org_id == org)).group_by(HiringRequirement.status))).all())
    pipeline = dict((await db.execute(select(CandidateShortlist.status, func.count()).where(CandidateShortlist.org_id == org)
                                      .group_by(CandidateShortlist.status))).all())
    sent = (await db.execute(select(func.count()).select_from(EmailDraft).where(EmailDraft.org_id == org, EmailDraft.status == "sent"))).scalar_one()
    pending_drafts = (await db.execute(select(func.count()).select_from(EmailDraft).where(EmailDraft.org_id == org, EmailDraft.status == "pending_approval"))).scalar_one()
    hr_replies = (await db.execute(select(func.count()).select_from(EmailMessage).where(EmailMessage.org_id == org, EmailMessage.hr_contact_id.is_not(None)))).scalar_one()
    upcoming = (await db.execute(select(Interview).where(Interview.org_id == org, Interview.status == "scheduled",
                                                         Interview.scheduled_at >= func.now()).order_by(Interview.scheduled_at).limit(8))).scalars().all()
    skills = (await db.execute(select(StudentSkill.skill, func.count()).join(CandidateProfile).join(Student)
                               .where(Student.agency_org_id == org).group_by(StudentSkill.skill).order_by(func.count().desc()).limit(15))).all()
    placements = (await db.execute(select(func.date_trunc("month", CandidateShortlist.placed_at).label("m"), func.count())
                                   .where(CandidateShortlist.org_id == org, CandidateShortlist.placed_at.is_not(None))
                                   .group_by("m").order_by("m"))).all()
    return {"students": n_students, "placed": placed, "placement_rate": round(100 * placed / n_students, 1) if n_students else 0,
            "requirements": reqs, "open_requirements": reqs.get("open", 0), "pipeline": pipeline,
            "emails_sent": sent, "drafts_pending_approval": pending_drafts, "hr_messages_received": hr_replies,
            "upcoming_interviews": rows(upcoming), "top_skills": [{"skill": s, "count": c} for s, c in skills],
            "placements_by_month": [{"month": m.date().isoformat(), "count": c} for m, c in placements if m]}


# ------------------------------------------------------------------ students
def _student_card(st: Student, prof: CandidateProfile | None) -> dict:
    return {**row(st), "full_name": st.user.full_name, "email": st.user.email, "invited": st.user.password_hash is None,
            "headline": prof.headline if prof else None, "completeness": prof.completeness if prof else 0,
            "highest_degree": prof.highest_degree if prof else None,
            "experience_months": prof.total_experience_months if prof else 0,
            "skills": [s.skill for s in prof.skills][:12] if prof else []}


@router.get("/students")
async def list_students(q: str | None = None, skill: list[str] = Query(default=[]), degree: str | None = None, min_exp_months: int | None = None,
                        status: str | None = None, page: int = 1, size: int = 25, p: Principal = Agency,
                        db: AsyncSession = Depends(get_db)):
    conds = [Student.agency_org_id == p.org_id]
    qy = select(Student).join(User, User.id == Student.user_id).outerjoin(CandidateProfile, CandidateProfile.student_id == Student.id)
    if q:
        conds.append(or_(User.full_name.ilike(f"%{q}%"), User.email.ilike(f"%{q}%"), CandidateProfile.headline.ilike(f"%{q}%")))
    for s in skill[:8]:
        conds.append(CandidateProfile.id.in_(select(StudentSkill.profile_id).where(StudentSkill.skill == tax.normalize_skill(s))))
    if degree:
        conds.append(CandidateProfile.highest_degree == degree)
    if min_exp_months is not None:
        conds.append(CandidateProfile.total_experience_months >= min_exp_months)
    if status:
        conds.append(Student.placement_status == status)
    qy = qy.where(and_(*conds)).order_by(Student.created_at.desc())
    res = await paginate(db, qy, page, size, mapper=lambda s: s)
    out = []
    for st in res["items"]:
        out.append(_student_card(st, await get_profile(db, st.id)))
    res["items"] = out
    return res


@router.get("/students/semantic-search")
async def semantic_search(q: str, limit: int = 20, p: Principal = Agency, db: AsyncSession = Depends(get_db)):
    vec = await embeddings.embed([q])
    if not vec:
        raise HTTPException(503, "Semantic search unavailable (embedding model not loaded)")
    dist = CandidateProfile.embedding.cosine_distance(vec[0])
    rs = (await db.execute(select(Student, dist.label("d")).join(CandidateProfile, CandidateProfile.student_id == Student.id)
                           .where(Student.agency_org_id == p.org_id, CandidateProfile.embedding.is_not(None))
                           .order_by(dist).limit(min(limit, 100)))).all()
    return [{**_student_card(st, await get_profile(db, st.id)), "similarity": round(1 - d, 3)} for st, d in rs]


class InviteIn(BaseModel):
    email: EmailStr
    full_name: str = Field(min_length=2, max_length=200)
    phone: str | None = None
    location: str | None = None


@router.post("/students")
async def add_student(body: InviteIn, p: Principal = Agency, db: AsyncSession = Depends(get_db)):
    email = body.email.lower()
    existing = (await db.execute(select(User).where(User.email == email))).scalar_one_or_none()
    agency = await db.get(Organization, p.org_id)
    if existing:
        if existing.role != "student":
            raise HTTPException(409, "This email belongs to a non-student account")
        st = (await db.execute(select(Student).where(Student.user_id == existing.id))).scalar_one()
        if st.agency_org_id == p.org_id:
            raise HTTPException(409, "Student is already managed by your agency")
        c = StudentConsent(student_id=st.id, grantee_org_id=p.org_id, scope="agency_management", status="pending",
                           purpose=f"{agency.name} would like to manage your placement: view your profile and resumes, match you to "
                                   f"employer requirements and coordinate interviews. Sharing with any employer needs your separate approval.",
                           requested_by=p.id)
        db.add(c)
        await db.flush()
        await notify(db, existing.id, "consent", f"{agency.name} wants to manage your placement", c.purpose,
                     data={"consent_id": str(c.id), "link": "/settings?tab=privacy"}, priority="high")
        await audit(db, "agency.student_link_requested", actor_user_id=p.id, org_id=p.org_id, target_type="student", target_id=st.id)
        return {"status": "consent_requested", "student_id": str(st.id)}
    org = Organization(name=f"{body.full_name} (personal)", kind="personal", slug=f"st-{uuid.uuid4().hex[:12]}")
    db.add(org)
    await db.flush()
    user = User(email=email, password_hash=None, full_name=body.full_name, role="student", org_id=org.id,
                notification_prefs={"email": {"approval": True, "interview": True, "hr": True}})
    token = make_invite(user)
    db.add(user)
    await db.flush()
    st = Student(user_id=user.id, org_id=org.id, agency_org_id=p.org_id, phone=body.phone, location=body.location,
                 preferences={"posted_within_days": 30})
    db.add(st)
    await db.flush()
    db.add(JobMonitor(student_id=st.id, frequency_minutes=60, next_run_at=datetime.now(UTC) + timedelta(minutes=10)))
    db.add(StudentConsent(student_id=st.id, grantee_org_id=p.org_id, scope="agency_management", status="pending",
                          purpose=f"{agency.name} created your TalentPilot account to manage your placement. Grant or deny this in "
                                  f"Settings → Privacy; denying removes the agency's access.", requested_by=p.id))
    link = f"{settings.frontend_url}/accept-invite?token={token}"
    res = await mailer.send([email], f"{agency.name} invited you to TalentPilot AI",
                            f"Hi {body.full_name.split()[0]},\n\n{agency.name} has created a TalentPilot AI account for you to help with job "
                            f"placement. Set your password here (valid 7 days):\n{link}\n\nYou control what is shared with employers.\n")
    await audit(db, "agency.student_created", actor_user_id=p.id, org_id=p.org_id, target_type="student", target_id=st.id)
    return {"status": "invited", "student_id": str(st.id), "invite_email": res.status,
            "invite_link": link if res.status != "sent" else None}


@router.get("/students/{sid}")
async def student_detail(sid: uuid.UUID, p: Principal = Agency, db: AsyncSession = Depends(get_db)):
    st = await agency_student(sid, p, db)
    prof = await get_profile(db, sid)
    apps = (await db.execute(select(Application).where(Application.student_id == sid).order_by(Application.updated_at.desc()))).scalars().all()
    sls = (await db.execute(select(CandidateShortlist, HiringRequirement.title).join(HiringRequirement)
                            .where(CandidateShortlist.student_id == sid, CandidateShortlist.org_id == p.org_id))).all()
    consents = (await db.execute(select(StudentConsent).where(StudentConsent.student_id == sid, StudentConsent.grantee_org_id == p.org_id)
                                 .order_by(StudentConsent.created_at.desc()))).scalars().all()
    resumes = (await db.execute(select(Resume).where(Resume.student_id == sid).order_by(Resume.created_at.desc()))).scalars().all()
    ivs = (await db.execute(select(Interview).where(Interview.student_id == sid, Interview.org_id == p.org_id))).scalars().all()
    return {"student": _student_card(st, prof), "profile": profile_to_dict(prof),
            "applications": [{**row(a), "job_title": a.job.title, "company_name": a.job.company_name} for a in apps],
            "shortlists": [{**row(s), "requirement_title": t} for s, t in sls], "consents": rows(consents),
            "resumes": rows(resumes, exclude={"parsed_text"}), "interviews": rows(ivs)}


class StudentPatch(BaseModel):
    placement_status: Literal["searching", "placed", "paused"] | None = None
    phone: str | None = None
    location: str | None = None


@router.patch("/students/{sid}")
async def patch_student(sid: uuid.UUID, body: StudentPatch, p: Principal = Agency, db: AsyncSession = Depends(get_db)):
    st = await agency_student(sid, p, db)
    for k, v in body.model_dump(exclude_unset=True).items():
        setattr(st, k, v)
    return row(st)


@router.post("/students/{sid}/resume")
async def upload_for_student(sid: uuid.UUID, file: UploadFile = File(...), p: Principal = Agency, db: AsyncSession = Depends(get_db)):
    await agency_student(sid, p, db)
    data = await file.read(settings.max_upload_mb * 1024 * 1024 + 1)
    if len(data) > settings.max_upload_mb * 1024 * 1024 or not data:
        raise HTTPException(413, "File empty or too large")
    try:
        mime = documents.sniff_mime(data, file.filename or "")
    except documents.RejectedFile as e:
        raise HTTPException(415, str(e))
    digest = sha256(data)
    if (await db.execute(select(Resume).where(Resume.student_id == sid, Resume.sha256 == digest))).scalar_one_or_none():
        raise HTTPException(409, "This file was already uploaded for the student")
    n = (await db.execute(select(func.count()).select_from(Resume).where(Resume.student_id == sid))).scalar_one()
    r = Resume(student_id=sid, filename=(file.filename or "resume")[:200], mime_type=mime, size_bytes=len(data), sha256=digest,
               storage_key=storage.put(f"resumes/{sid}", data, documents.ALLOWED[mime]), is_primary=n == 0, label="Uploaded by agency")
    db.add(r)
    await db.flush()
    run_id = await orchestrator.enqueue(db, "student_onboarding", {"resume_id": r.id, "student_id": sid}, org_id=p.org_id,
                                        user_id=p.id, idempotency_key=f"resume:{r.id}")
    await audit(db, "agency.resume_uploaded", actor_user_id=p.id, org_id=p.org_id, target_type="student", target_id=sid)
    return {**row(r, exclude={"parsed_text"}), "workflow_run_id": str(run_id) if run_id else None}


@router.get("/students-export")
async def export_students(p: Principal = Agency, db: AsyncSession = Depends(get_db)):
    sts = (await db.execute(select(Student).where(Student.agency_org_id == p.org_id))).scalars().all()
    data = []
    for st in sts:
        prof = await get_profile(db, st.id)
        data.append([st.user.full_name, st.user.email, st.location or "", st.placement_status, prof.highest_degree if prof else "",
                     round((prof.total_experience_months if prof else 0) / 12, 1), ", ".join(s.skill for s in prof.skills) if prof else ""])
    await audit(db, "agency.students_exported", actor_user_id=p.id, org_id=p.org_id, count=len(data))
    return csv_response("students.csv", ["Name", "Email", "Location", "Status", "Degree", "Experience (yrs)", "Skills"], data)


# ------------------------------------------------------------------ companies & HR contacts
class CompanyIn(BaseModel):
    name: str = Field(min_length=1, max_length=200)
    domain: str | None = None
    careers_url: str | None = None
    industry: str | None = None
    company_type: Literal["startup", "mnc", "sme", "unknown"] = "unknown"
    location: str | None = None
    notes: str | None = None


@router.get("/companies")
async def list_companies(q: str | None = None, p: Principal = Agency, db: AsyncSession = Depends(get_db)):
    qy = select(Company).where(Company.owner_org_id == p.org_id)
    if q:
        qy = qy.where(Company.name.ilike(f"%{q}%"))
    return rows((await db.execute(qy.order_by(Company.name))).scalars().all())


@router.post("/companies")
async def create_company(body: CompanyIn, p: Principal = Agency, db: AsyncSession = Depends(get_db)):
    nn = re.sub(r"[^a-z0-9]+", " ", body.name.lower()).strip()
    if (await db.execute(select(Company).where(Company.owner_org_id == p.org_id, Company.normalized_name == nn))).scalar_one_or_none():
        raise HTTPException(409, "Company already exists")
    c = Company(**body.model_dump(), normalized_name=nn, owner_org_id=p.org_id, verification="manual")
    db.add(c)
    await db.flush()
    return row(c)


@router.patch("/companies/{cid}")
async def update_company(cid: uuid.UUID, body: CompanyIn, p: Principal = Agency, db: AsyncSession = Depends(get_db)):
    c = await get_or_404(db, Company, cid, org_id=p.org_id, org_field="owner_org_id")
    for k, v in body.model_dump().items():
        setattr(c, k, v)
    return row(c)


@router.delete("/companies/{cid}")
async def delete_company(cid: uuid.UUID, p: Principal = Agency, db: AsyncSession = Depends(get_db)):
    c = await get_or_404(db, Company, cid, org_id=p.org_id, org_field="owner_org_id")
    await db.delete(c)
    return {"ok": True}


class ContactIn(BaseModel):
    name: str = Field(min_length=1, max_length=200)
    email: EmailStr
    phone: str | None = None
    title: str | None = None
    company_id: uuid.UUID | None = None
    linkedin_url: str | None = None
    notes: str | None = None
    status: Literal["active", "inactive", "do_not_contact"] = "active"


@router.get("/contacts")
async def list_contacts(q: str | None = None, company_id: uuid.UUID | None = None, p: Principal = Agency, db: AsyncSession = Depends(get_db)):
    qy = select(HRContact).where(HRContact.org_id == p.org_id)
    if q:
        qy = qy.where(or_(HRContact.name.ilike(f"%{q}%"), HRContact.email.ilike(f"%{q}%")))
    if company_id:
        qy = qy.where(HRContact.company_id == company_id)
    cs = (await db.execute(qy.order_by(HRContact.name))).scalars().all()
    names = {c.id: c.name for c in (await db.execute(select(Company).where(Company.owner_org_id == p.org_id))).scalars()}
    return [{**row(c), "company_name": names.get(c.company_id)} for c in cs]


async def _check_company(db, p, company_id):
    if company_id:
        await get_or_404(db, Company, company_id, org_id=p.org_id, org_field="owner_org_id")


@router.post("/contacts")
async def create_contact(body: ContactIn, p: Principal = Agency, db: AsyncSession = Depends(get_db)):
    await _check_company(db, p, body.company_id)
    if (await db.execute(select(HRContact).where(HRContact.org_id == p.org_id, HRContact.email == body.email.lower()))).scalar_one_or_none():
        raise HTTPException(409, "Contact with this email already exists")
    c = HRContact(org_id=p.org_id, **{**body.model_dump(), "email": body.email.lower()})
    db.add(c)
    await db.flush()
    return row(c)


@router.patch("/contacts/{cid}")
async def update_contact(cid: uuid.UUID, body: ContactIn, p: Principal = Agency, db: AsyncSession = Depends(get_db)):
    c = await get_or_404(db, HRContact, cid, org_id=p.org_id)
    await _check_company(db, p, body.company_id)
    for k, v in body.model_dump().items():
        setattr(c, k, v.lower() if k == "email" else v)
    return row(c)


@router.delete("/contacts/{cid}")
async def delete_contact(cid: uuid.UUID, p: Principal = Agency, db: AsyncSession = Depends(get_db)):
    await db.delete(await get_or_404(db, HRContact, cid, org_id=p.org_id))
    return {"ok": True}


@router.get("/contacts/{cid}/history")
async def contact_history(cid: uuid.UUID, p: Principal = Agency, db: AsyncSession = Depends(get_db)):
    c = await get_or_404(db, HRContact, cid, org_id=p.org_id)
    sent = (await db.execute(select(EmailDraft).where(EmailDraft.org_id == p.org_id, EmailDraft.hr_contact_id == cid)
                             .order_by(EmailDraft.created_at.desc()))).scalars().all()
    recv = (await db.execute(select(EmailMessage).where(EmailMessage.org_id == p.org_id, EmailMessage.hr_contact_id == cid)
                             .order_by(EmailMessage.received_at.desc()))).scalars().all()
    reqs = (await db.execute(select(HiringRequirement).where(HiringRequirement.org_id == p.org_id, HiringRequirement.hr_contact_id == cid))).scalars().all()
    return {"contact": row(c), "sent": rows(sent), "received": rows(recv, exclude={"body_text"}), "requirements": rows(reqs, exclude={"raw_text"})}


# ------------------------------------------------------------------ hiring requirements
class ExtractIn(BaseModel):
    title: str = Field(min_length=2, max_length=300)
    text: str = Field(min_length=10, max_length=60000)


@router.post("/requirements/extract")
async def extract(body: ExtractIn, p: Principal = Agency):
    return recruiting.extract_requirement(body.title, body.text)


class RequirementIn(BaseModel):
    title: str = Field(min_length=2, max_length=300)
    raw_text: str = ""
    company_id: uuid.UUID | None = None
    hr_contact_id: uuid.UUID | None = None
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
    other_criteria: list[str] = []
    status: Literal["draft", "open", "on_hold", "filled", "closed"] = "open"
    deadline: datetime | None = None
    source: Literal["manual", "email"] = "manual"
    source_email_id: uuid.UUID | None = None


def _req_access(p: Principal):
    return or_(HiringRequirement.org_id == p.org_id, HiringRequirement.shared_with_org_id == p.org_id)


async def _get_req(db, p, rid) -> HiringRequirement:
    r = await db.get(HiringRequirement, rid)
    if not r or (r.org_id != p.org_id and r.shared_with_org_id != p.org_id):
        raise HTTPException(404, "Requirement not found")
    return r


@router.get("/requirements")
async def list_requirements(status: str | None = None, q: str | None = None, p: Principal = Agency, db: AsyncSession = Depends(get_db)):
    qy = select(HiringRequirement).where(_req_access(p))
    if status:
        qy = qy.where(HiringRequirement.status == status)
    if q:
        qy = qy.where(HiringRequirement.title.ilike(f"%{q}%"))
    reqs = (await db.execute(qy.order_by(HiringRequirement.created_at.desc()))).scalars().all()
    counts = dict((await db.execute(select(CandidateShortlist.requirement_id, func.count()).where(CandidateShortlist.org_id == p.org_id,
                                                                                                 CandidateShortlist.eligible.is_(True))
                                    .group_by(CandidateShortlist.requirement_id))).all())
    out = []
    for r in reqs:
        comp = await db.get(Company, r.company_id) if r.company_id else None
        out.append({**row(r, exclude={"raw_text"}), "company_name": comp.name if comp else None,
                    "eligible_candidates": counts.get(r.id, 0), "from_employer": r.org_id != p.org_id})
    return out


@router.post("/requirements")
async def create_requirement(body: RequirementIn, p: Principal = Agency, db: AsyncSession = Depends(get_db)):
    await _check_company(db, p, body.company_id)
    if body.hr_contact_id:
        await get_or_404(db, HRContact, body.hr_contact_id, org_id=p.org_id)
    if body.source_email_id:
        await get_or_404(db, EmailMessage, body.source_email_id, org_id=p.org_id)
    data = body.model_dump()
    if body.raw_text and not (body.required_skills or body.preferred_skills):
        ex = recruiting.extract_requirement(body.title, body.raw_text)
        for k, v in ex.items():
            if not data.get(k):
                data[k] = v
    data["required_skills"] = [tax.normalize_skill(s) for s in data["required_skills"]]
    data["preferred_skills"] = [tax.normalize_skill(s) for s in data["preferred_skills"]]
    r = HiringRequirement(org_id=p.org_id, created_by=p.id, **data)
    db.add(r)
    await db.flush()
    await audit(db, "requirement.created", actor_user_id=p.id, org_id=p.org_id, target_type="requirement", target_id=r.id)
    return row(r)


@router.get("/requirements/{rid}")
async def get_requirement(rid: uuid.UUID, p: Principal = Agency, db: AsyncSession = Depends(get_db)):
    r = await _get_req(db, p, rid)
    comp = await db.get(Company, r.company_id) if r.company_id else None
    contact = await db.get(HRContact, r.hr_contact_id) if r.hr_contact_id else None
    drafts = (await db.execute(select(EmailDraft).where(EmailDraft.requirement_id == rid, EmailDraft.org_id == p.org_id)
                               .order_by(EmailDraft.created_at.desc()))).scalars().all()
    return {**row(r), "company": row(comp) if comp else None, "contact": row(contact) if contact else None,
            "drafts": rows(drafts), "from_employer": r.org_id != p.org_id}


@router.patch("/requirements/{rid}")
async def update_requirement(rid: uuid.UUID, body: RequirementIn, p: Principal = Agency, db: AsyncSession = Depends(get_db)):
    r = await _get_req(db, p, rid)
    if r.org_id != p.org_id:
        raise HTTPException(403, "Employer-owned requirements can only be edited by the employer")
    await _check_company(db, p, body.company_id)
    if body.hr_contact_id:
        await get_or_404(db, HRContact, body.hr_contact_id, org_id=p.org_id)
    for k, v in body.model_dump().items():
        if k in ("required_skills", "preferred_skills"):
            v = [tax.normalize_skill(s) for s in v]
        setattr(r, k, v)
    return row(r)


@router.delete("/requirements/{rid}")
async def delete_requirement(rid: uuid.UUID, p: Principal = Agency, db: AsyncSession = Depends(get_db)):
    r = await _get_req(db, p, rid)
    if r.org_id != p.org_id:
        raise HTTPException(403, "Cannot delete an employer's requirement")
    await db.delete(r)
    return {"ok": True}


@router.post("/requirements/{rid}/match")
async def run_matching(rid: uuid.UUID, p: Principal = Agency, db: AsyncSession = Depends(get_db)):
    await _get_req(db, p, rid)
    try:
        res = await recruiting.match_requirement(RunContext(db=db, org_id=p.org_id, user_id=p.id), requirement_id=rid, agency_org_id=p.org_id)
    except AgentDisabled as e:
        raise HTTPException(503, str(e))
    return res


def _sl_out(sl: CandidateShortlist, st: Student, prof: CandidateProfile | None) -> dict:
    return {**row(sl), "student": {"id": str(st.id), "full_name": st.user.full_name, "email": st.user.email, "location": st.location,
                                   "headline": prof.headline if prof else None, "highest_degree": prof.highest_degree if prof else None,
                                   "experience_months": prof.total_experience_months if prof else 0}}


@router.get("/requirements/{rid}/shortlist")
async def get_shortlist(rid: uuid.UUID, eligible_only: bool = False, p: Principal = Agency, db: AsyncSession = Depends(get_db)):
    await _get_req(db, p, rid)
    q = select(CandidateShortlist).where(CandidateShortlist.requirement_id == rid, CandidateShortlist.org_id == p.org_id)
    if eligible_only:
        q = q.where(CandidateShortlist.eligible.is_(True))
    out = []
    for sl in (await db.execute(q.order_by(CandidateShortlist.rank))).scalars():
        st = await db.get(Student, sl.student_id)
        out.append(_sl_out(sl, st, await get_profile(db, st.id)))
    return out


AGENCY_SL_STATES = ["matched", "agency_review", "consent_requested", "consent_granted", "sent_to_employer", "employer_review",
                    "interview", "selected", "rejected", "placed", "withdrawn"]


class ShortlistPatch(BaseModel):
    status: Literal["matched", "agency_review", "employer_review", "interview", "selected", "rejected", "placed", "withdrawn"] | None = None
    employer_feedback: str | None = None


EMPLOYER_FACING = ("employer_review", "interview", "selected", "placed")


async def _require_share_consent(db, p, sl: CandidateShortlist) -> None:
    """Employer-facing stages imply the employer knows the candidate: require eligibility and live consent."""
    if not sl.eligible:
        raise HTTPException(400, "Candidate does not meet mandatory requirements")
    req = await db.get(HiringRequirement, sl.requirement_id)
    if not await recruiting.consent_granted(db, sl.student_id, p.org_id, req.id, req.company_id):
        raise HTTPException(403, "The student hasn't consented to sharing their profile with this employer")


async def _own_sl(db, p, sid) -> CandidateShortlist:
    sl = await db.get(CandidateShortlist, sid)
    if not sl or sl.org_id != p.org_id:
        raise HTTPException(404, "Shortlist entry not found")
    return sl


@router.patch("/shortlist/{sid}")
async def patch_shortlist(sid: uuid.UUID, body: ShortlistPatch, p: Principal = Agency, db: AsyncSession = Depends(get_db)):
    sl = await _own_sl(db, p, sid)
    if body.status:
        if body.status in EMPLOYER_FACING:
            await _require_share_consent(db, p, sl)
        sl.status = body.status
        if body.status == "placed":
            sl.placed_at = datetime.now(UTC)
            st = await db.get(Student, sl.student_id)
            st.placement_status = "placed"
            await notify(db, st.user_id, "application", "Congratulations on your placement!", "Your agency marked you as placed.",
                         priority="high", dedupe_key=f"placed:{sl.id}")
        elif body.status in ("selected", "rejected"):
            st = await db.get(Student, sl.student_id)
            req = await db.get(HiringRequirement, sl.requirement_id)
            await notify(db, st.user_id, "application", f"Update on {req.title}: {body.status}",
                         "Your agency updated the outcome for this opportunity.", priority="high",
                         dedupe_key=f"sl:{sl.id}:{body.status}")
    if body.employer_feedback is not None:
        sl.employer_feedback = body.employer_feedback
    await audit(db, "shortlist.updated", actor_user_id=p.id, org_id=p.org_id, target_type="shortlist", target_id=sid, status=body.status)
    return row(sl)


@router.post("/shortlist/{sid}/request-consent")
async def request_consent(sid: uuid.UUID, p: Principal = Agency, db: AsyncSession = Depends(get_db)):
    sl = await _own_sl(db, p, sid)
    if not sl.eligible:
        raise HTTPException(400, "Candidate does not meet mandatory requirements; consent is not requested for ineligible candidates")
    req = await db.get(HiringRequirement, sl.requirement_id)
    comp = await db.get(Company, req.company_id) if req.company_id else None
    existing = (await db.execute(select(StudentConsent).where(StudentConsent.student_id == sl.student_id, StudentConsent.grantee_org_id == p.org_id,
                                                              StudentConsent.scope == "share_with_employer", StudentConsent.requirement_id == req.id,
                                                              StudentConsent.status.in_(["pending", "granted"])))).scalar_one_or_none()
    if existing:
        return row(existing)
    agency = await db.get(Organization, p.org_id)
    c = StudentConsent(student_id=sl.student_id, grantee_org_id=p.org_id, scope="share_with_employer", company_id=req.company_id,
                       requirement_id=req.id, status="pending", requested_by=p.id,
                       expires_at=datetime.now(UTC) + timedelta(days=90),
                       purpose=f"{agency.name} wants to share your profile (education, skills, experience, projects and match summary — "
                               f"not your phone or email) with {comp.name if comp else 'the employer'} for the role '{req.title}'.")
    db.add(c)
    await db.flush()
    sl.status, sl.consent_id = "consent_requested", c.id
    st = await db.get(Student, sl.student_id)
    await notify(db, st.user_id, "consent", f"Approve sharing your profile for {req.title}?", c.purpose,
                 data={"consent_id": str(c.id), "link": "/settings?tab=privacy"}, priority="high")
    await audit(db, "consent.requested", actor_user_id=p.id, org_id=p.org_id, target_type="student", target_id=sl.student_id, requirement=str(req.id))
    return row(c)


@router.post("/shortlist/{sid}/send-to-employer")
async def send_to_employer(sid: uuid.UUID, p: Principal = Agency, db: AsyncSession = Depends(get_db)):
    """For employer-originated requirements: share the candidate with the employer in-portal (requires consent)."""
    sl = await _own_sl(db, p, sid)
    req = await db.get(HiringRequirement, sl.requirement_id)
    if req.org_id == p.org_id:
        raise HTTPException(400, "This requirement isn't from an employer on TalentPilot; use HR email outreach instead")
    if not sl.eligible:
        raise HTTPException(400, "Candidate does not meet mandatory requirements")
    if not await recruiting.consent_granted(db, sl.student_id, p.org_id, req.id, req.company_id):
        raise HTTPException(403, "Student has not consented to sharing with this employer")
    sl.status = "sent_to_employer"
    for u in (await db.execute(select(User).where(User.org_id == req.org_id))).scalars():
        await notify(db, u.id, "hr", f"New candidate recommended for {req.title}", "Review the candidate in your portal.",
                     data={"requirement_id": str(req.id), "link": f"/employer/requirements/{req.id}"}, dedupe_key=f"sent:{sl.id}:{u.id}")
    await audit(db, "candidate.shared_with_employer", actor_user_id=p.id, org_id=p.org_id, target_type="shortlist", target_id=sid,
                employer_org=str(req.org_id))
    return row(sl)


class OutreachIn(BaseModel):
    shortlist_ids: list[uuid.UUID]


@router.post("/requirements/{rid}/outreach")
async def outreach(rid: uuid.UUID, body: OutreachIn, p: Principal = Agency, db: AsyncSession = Depends(get_db)):
    await _get_req(db, p, rid)
    try:
        return await recruiting.draft_outreach(RunContext(db=db, org_id=p.org_id, user_id=p.id), requirement_id=rid,
                                               shortlist_ids=body.shortlist_ids, agency_org_id=p.org_id, sender_name=p.user.full_name)
    except (ValueError, PermissionError) as e:
        raise HTTPException(400, str(e))


@router.post("/requirements/{rid}/follow-up")
async def follow_up(rid: uuid.UUID, p: Principal = Agency, db: AsyncSession = Depends(get_db)):
    await _get_req(db, p, rid)
    try:
        return await recruiting.draft_follow_up(RunContext(db=db, org_id=p.org_id, user_id=p.id), requirement_id=rid,
                                                agency_org_id=p.org_id, sender_name=p.user.full_name)
    except (ValueError, PermissionError) as e:
        raise HTTPException(400, str(e))


# ------------------------------------------------------------------ pipeline, interviews, placements
@router.get("/pipeline")
async def pipeline(requirement_id: uuid.UUID | None = None, p: Principal = Agency, db: AsyncSession = Depends(get_db)):
    q = select(CandidateShortlist, HiringRequirement.title).join(HiringRequirement).where(
        CandidateShortlist.org_id == p.org_id, CandidateShortlist.eligible.is_(True))
    if requirement_id:
        q = q.where(CandidateShortlist.requirement_id == requirement_id)
    cols: dict[str, list] = {s: [] for s in AGENCY_SL_STATES}
    for sl, title in (await db.execute(q.order_by(CandidateShortlist.updated_at.desc()))).all():
        st = await db.get(Student, sl.student_id)
        cols.setdefault(sl.status, []).append({**_sl_out(sl, st, None), "requirement_title": title})
    return cols


class AgencyInterviewIn(BaseModel):
    shortlist_id: uuid.UUID
    title: str
    scheduled_at: datetime
    duration_minutes: int = 60
    mode: Literal["online", "onsite", "phone"] = "online"
    location: str | None = None
    round_name: str | None = None
    notes: str | None = None


@router.get("/interviews")
async def list_interviews(p: Principal = Agency, db: AsyncSession = Depends(get_db)):
    ivs = (await db.execute(select(Interview).where(Interview.org_id == p.org_id).order_by(Interview.scheduled_at.desc()))).scalars().all()
    out = []
    for iv in ivs:
        st = await db.get(Student, iv.student_id)
        out.append({**row(iv), "student_name": st.user.full_name})
    return out


@router.post("/interviews")
async def create_interview(body: AgencyInterviewIn, p: Principal = Agency, db: AsyncSession = Depends(get_db)):
    sl = await _own_sl(db, p, body.shortlist_id)
    await _require_share_consent(db, p, sl)
    req = await db.get(HiringRequirement, sl.requirement_id)
    iv = Interview(student_id=sl.student_id, shortlist_id=sl.id, company_id=req.company_id, org_id=p.org_id,
                   **body.model_dump(exclude={"shortlist_id"}))
    db.add(iv)
    sl.status = "interview"
    await db.flush()
    st = await db.get(Student, sl.student_id)
    await notify(db, st.user_id, "interview", f"Interview scheduled: {body.title}",
                 f"{body.scheduled_at:%a %d %b %Y, %H:%M} UTC · {body.mode}" + (f" · {body.location}" if body.location else ""),
                 data={"interview_id": str(iv.id), "link": "/student/interviews"}, priority="high")
    return row(iv)


class InterviewPatch(BaseModel):
    status: Literal["scheduled", "completed", "cancelled", "no_show"] | None = None
    outcome: str | None = None
    scheduled_at: datetime | None = None
    notes: str | None = None
    location: str | None = None


@router.patch("/interviews/{iid}")
async def update_interview(iid: uuid.UUID, body: InterviewPatch, p: Principal = Agency, db: AsyncSession = Depends(get_db)):
    iv = await get_or_404(db, Interview, iid, org_id=p.org_id)
    for k, v in body.model_dump(exclude_unset=True).items():
        setattr(iv, k, v)
    if body.scheduled_at:
        iv.reminder_sent_at = None
        st = await db.get(Student, iv.student_id)
        await notify(db, st.user_id, "interview", f"Interview rescheduled: {iv.title}", f"New time: {body.scheduled_at:%a %d %b %Y, %H:%M} UTC",
                     priority="high")
    return row(iv)


@router.get("/placements")
async def placements(p: Principal = Agency, db: AsyncSession = Depends(get_db)):
    q = (select(CandidateShortlist, HiringRequirement.title, HiringRequirement.company_id).join(HiringRequirement)
         .where(CandidateShortlist.org_id == p.org_id, CandidateShortlist.status.in_(["placed", "selected"]))
         .order_by(CandidateShortlist.placed_at.desc().nulls_last()))
    out = []
    for sl, title, cid in (await db.execute(q)).all():
        st = await db.get(Student, sl.student_id)
        comp = await db.get(Company, cid) if cid else None
        out.append({**row(sl), "student_name": st.user.full_name, "requirement_title": title, "company_name": comp.name if comp else None})
    return out


@router.get("/pipeline-export")
async def export_pipeline(p: Principal = Agency, db: AsyncSession = Depends(get_db)):
    q = (select(CandidateShortlist, HiringRequirement.title).join(HiringRequirement).where(CandidateShortlist.org_id == p.org_id))
    data = []
    for sl, title in (await db.execute(q)).all():
        st = await db.get(Student, sl.student_id)
        data.append([title, st.user.full_name, round(sl.score, 1), "yes" if sl.eligible else "no", sl.status,
                     sl.placed_at.isoformat() if sl.placed_at else ""])
    return csv_response("pipeline.csv", ["Requirement", "Candidate", "Score", "Eligible", "Status", "Placed at"], data)


# ------------------------------------------------------------------ team
@router.get("/team")
async def team(p: Principal = Agency, db: AsyncSession = Depends(get_db)):
    ms = (await db.execute(select(AgencyMember, User).join(User, User.id == AgencyMember.user_id).where(AgencyMember.org_id == p.org_id))).all()
    return [{**row(m), "full_name": u.full_name, "email": u.email, "role": u.role, "active": u.is_active, "invited": u.password_hash is None}
            for m, u in ms]


class MemberIn(BaseModel):
    email: EmailStr
    full_name: str
    role: Literal["agency_admin", "recruiter"] = "recruiter"
    title: str | None = None


@router.post("/team")
async def add_member(body: MemberIn, p: Principal = AgencyAdmin, db: AsyncSession = Depends(get_db)):
    if (await db.execute(select(User).where(User.email == body.email.lower()))).scalar_one_or_none():
        raise HTTPException(409, "Email already registered")
    u = User(email=body.email.lower(), password_hash=None, full_name=body.full_name, role=body.role, org_id=p.org_id)
    tok = make_invite(u)
    db.add(u)
    await db.flush()
    db.add(AgencyMember(org_id=p.org_id, user_id=u.id, member_role="admin" if body.role == "agency_admin" else "recruiter", title=body.title))
    link = f"{settings.frontend_url}/accept-invite?token={tok}"
    res = await mailer.send([u.email], "You've been invited to TalentPilot AI", f"Join your team on TalentPilot AI:\n{link}\n")
    await audit(db, "team.member_invited", actor_user_id=p.id, org_id=p.org_id, target_type="user", target_id=u.id)
    return {"user_id": str(u.id), "invite_email": res.status, "invite_link": link if res.status != "sent" else None}


@router.delete("/team/{uid}")
async def remove_member(uid: uuid.UUID, p: Principal = AgencyAdmin, db: AsyncSession = Depends(get_db)):
    u = await db.get(User, uid)
    if not u or u.org_id != p.org_id or u.id == p.id:
        raise HTTPException(404, "Member not found")
    u.is_active = False
    u.token_version += 1
    return {"ok": True}
