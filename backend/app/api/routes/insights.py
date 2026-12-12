"""Company interview playbooks (built from experiences students share) and rejection debriefs."""
import uuid
from datetime import UTC, date, datetime
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.common import row
from app.core.db import get_db
from app.core.deps import current_student, require_role
from app.models import Application, Interview, InterviewReport, Job, JobMatch, RejectionDebrief, Student
from app.services import debrief, playbook
from app.services.events import audit
from app.services.linkedin import norm_company

router = APIRouter(tags=["insights"], dependencies=[Depends(require_role("student"))])
MAX_REPORTS = 100


# ------------------------------------------------------------------ playbooks
@router.get("/playbooks")
async def list_playbooks(q: str | None = None, db: AsyncSession = Depends(get_db)):
    return {"companies": await playbook.companies(db, q), "round_kinds": playbook.ROUND_KINDS,
            "min_contributors": playbook.MIN_CONTRIBUTORS}


@router.get("/playbooks/company")
async def get_playbook(name: str, st: Student = Depends(current_student), db: AsyncSession = Depends(get_db)):
    p = await playbook.build(db, name[:200])
    if p is None:
        raise HTTPException(404, "Company not found")
    cn = p["company_norm"]
    # The student's own jobs at this company, so the page can offer practice for one of them.
    apps = (await db.execute(select(Application).where(Application.student_id == st.id))).scalars().all()
    matches = (await db.execute(select(JobMatch).join(Job).where(JobMatch.student_id == st.id, Job.is_active.is_(True),
                                                                 func.lower(Job.company_name).contains(cn.split()[0]))
                                .order_by(JobMatch.overall.desc()).limit(50))).scalars().all()
    jobs: dict[str, dict] = {}
    for j, how in [(a.job, "applied") for a in apps] + [(m.job, "match") for m in matches]:
        if norm_company(j.company_name) == cn and str(j.id) not in jobs:
            jobs[str(j.id)] = {"id": str(j.id), "title": j.title, "how": how}
    mine = (await db.execute(select(func.count()).select_from(InterviewReport).where(
        InterviewReport.student_id == st.id, InterviewReport.company_norm == cn))).scalar_one()
    return {**p, "my_jobs": list(jobs.values())[:10], "my_reports": mine, "round_kinds": playbook.ROUND_KINDS}


class RoundIn(BaseModel):
    kind: str = Field(max_length=30)
    name: str | None = Field(default=None, max_length=80)
    duration_minutes: int | None = Field(default=None, ge=1, le=600)
    topics: list[str] = Field(default_factory=list, max_length=15)
    questions: list[str] = Field(default_factory=list, max_length=15)
    notes: str | None = Field(default=None, max_length=1000)


class ReportIn(BaseModel):
    company_name: str = Field(min_length=2, max_length=200)
    role_title: str = Field(min_length=2, max_length=200)
    level: Literal["internship", "fresher", "experienced"] = "fresher"
    interviewed_on: date
    mode: Literal["online", "onsite", "campus", "mixed"] = "online"
    outcome: Literal["selected", "rejected", "waiting", "withdrew"] = "waiting"
    difficulty: int = Field(default=3, ge=1, le=5)
    rounds: list[RoundIn] = Field(min_length=1, max_length=10)
    tips: str | None = Field(default=None, max_length=3000)
    interview_id: uuid.UUID | None = None
    application_id: uuid.UUID | None = None


class ReportEdit(BaseModel):
    outcome: Literal["selected", "rejected", "waiting", "withdrew"] | None = None
    difficulty: int | None = Field(default=None, ge=1, le=5)
    rounds: list[RoundIn] | None = Field(default=None, min_length=1, max_length=10)
    tips: str | None = Field(default=None, max_length=3000)
    hidden: bool | None = None


def _report_out(r: InterviewReport) -> dict:
    return {**row(r, exclude={"student_id"}), "round_labels": {k: playbook.ROUND_KINDS[k] for k in {x["kind"] for x in r.rounds}}}


def _apply_content(r: InterviewReport, rounds: list[RoundIn] | None, tips: str | None, set_tips: bool) -> None:
    if rounds is not None:
        r.rounds = playbook.clean_rounds([x.model_dump() for x in rounds])
        if not any(x["topics"] or x["questions"] or x["notes"] for x in r.rounds):
            raise HTTPException(422, "Add at least one topic, question or note so the report helps others.")
    if set_tips:
        r.tips = playbook.scrub(tips, 3000) or None
    r.flags = playbook.moderation_flags(r.rounds, r.tips)
    if r.flags and r.status == "published":
        r.status = "flagged"  # held back from playbooks until an admin looks at it
    elif not r.flags and r.status == "flagged":
        r.status = "published"


@router.get("/student/interview-reports")
async def my_reports(st: Student = Depends(current_student), db: AsyncSession = Depends(get_db)):
    rs = (await db.execute(select(InterviewReport).where(InterviewReport.student_id == st.id)
                           .order_by(InterviewReport.interviewed_on.desc()))).scalars().all()
    return [_report_out(r) for r in rs]


@router.get("/student/interview-reports/prefill")
async def prefill(interview_id: uuid.UUID | None = None, application_id: uuid.UUID | None = None,
                  st: Student = Depends(current_student), db: AsyncSession = Depends(get_db)):
    """Fill the share form from one of the student's interviews or applications."""
    iv = await db.get(Interview, interview_id) if interview_id else None
    if iv and iv.student_id != st.id:
        iv = None
    app = await db.get(Application, application_id or (iv.application_id if iv else None)) if (application_id or iv) else None
    if app and app.student_id != st.id:
        app = None
    if not app and not iv:
        return {}
    rounds = []
    if app:
        for x in (await db.execute(select(Interview).where(Interview.application_id == app.id).order_by(Interview.scheduled_at))).scalars():
            rounds.append({"kind": _guess_kind(f"{x.round_name or ''} {x.title}"), "name": x.round_name or x.title[:80],
                           "duration_minutes": x.duration_minutes, "topics": [], "questions": [], "notes": ""})
    when = (iv.scheduled_at if iv else app.updated_at).date()
    outcome = {"rejected": "rejected", "selected": "selected", "offer_received": "selected", "joined": "selected",
               "withdrawn": "withdrew"}.get(app.status if app else "", "waiting")
    return {"company_name": app.job.company_name if app else (iv.title if iv else ""), "role_title": app.job.title if app else "",
            "interviewed_on": when.isoformat(), "mode": (iv.mode if iv and iv.mode in ("online", "onsite") else "online"),
            "outcome": outcome, "rounds": rounds, "interview_id": str(iv.id) if iv else None,
            "application_id": str(app.id) if app else None}


def _guess_kind(name: str) -> str:
    n = name.lower()
    for kind, words in (("online_test", ("test", "assessment", "aptitude", "oa ")), ("coding", ("coding", "dsa", "programming")),
                        ("system_design", ("design",)), ("group_discussion", ("group", "gd")), ("hr", ("hr", "human resources")),
                        ("managerial", ("manager", "managerial")), ("assignment", ("assignment", "take-home", "take home")),
                        ("technical", ("technical", "tech"))):
        if any(w in n for w in words):
            return kind
    return "technical"


@router.post("/student/interview-reports")
async def create_report(body: ReportIn, st: Student = Depends(current_student), db: AsyncSession = Depends(get_db)):
    n = (await db.execute(select(func.count()).select_from(InterviewReport).where(InterviewReport.student_id == st.id))).scalar_one()
    if n >= MAX_REPORTS:
        raise HTTPException(400, "You've shared the maximum number of interview reports.")
    if body.interviewed_on > datetime.now(UTC).date():
        raise HTTPException(422, "Share an interview after it has happened.")
    for fk, model in ((body.interview_id, Interview), (body.application_id, Application)):
        if fk:
            obj = await db.get(model, fk)
            if not obj or obj.student_id != st.id:
                raise HTTPException(404, "Interview or application not found")
    if body.interview_id and (await db.execute(select(InterviewReport.id).where(
            InterviewReport.student_id == st.id, InterviewReport.interview_id == body.interview_id))).scalar_one_or_none():
        raise HTTPException(409, "You've already shared this interview. Edit the existing report instead.")
    cn = norm_company(body.company_name)
    if not cn:
        raise HTTPException(422, "Enter the company name")
    app = await db.get(Application, body.application_id) if body.application_id else None
    r = InterviewReport(student_id=st.id, interview_id=body.interview_id, application_id=body.application_id,
                        company_id=app.job.company_id if app else None, company_name=playbook.scrub(body.company_name, 200),
                        company_norm=cn, role_title=playbook.scrub(body.role_title, 200), level=body.level,
                        interviewed_on=body.interviewed_on.replace(day=1), mode=body.mode, outcome=body.outcome,
                        difficulty=body.difficulty, status="published")
    _apply_content(r, body.rounds, body.tips, True)
    db.add(r)
    await db.flush()
    await audit(db, "interview_report.created", actor_user_id=st.user_id, org_id=st.org_id, target_type="interview_report", target_id=r.id)
    return _report_out(r)


async def _own_report(db, st, rid) -> InterviewReport:
    r = await db.get(InterviewReport, rid)
    if not r or r.student_id != st.id:
        raise HTTPException(404, "Report not found")
    return r


@router.patch("/student/interview-reports/{rid}")
async def edit_report(rid: uuid.UUID, body: ReportEdit, st: Student = Depends(current_student), db: AsyncSession = Depends(get_db)):
    r = await _own_report(db, st, rid)
    if body.outcome:
        r.outcome = body.outcome
    if body.difficulty:
        r.difficulty = body.difficulty
    if body.hidden is not None and r.status != "flagged":
        r.status = "hidden" if body.hidden else "published"
    _apply_content(r, body.rounds, body.tips, "tips" in body.model_fields_set)
    await db.flush()
    return _report_out(r)


@router.delete("/student/interview-reports/{rid}")
async def delete_report(rid: uuid.UUID, st: Student = Depends(current_student), db: AsyncSession = Depends(get_db)):
    await db.delete(await _own_report(db, st, rid))
    return {"ok": True}


# ------------------------------------------------------------------ rejection debriefs
@router.get("/student/debriefs")
async def list_debriefs(st: Student = Depends(current_student), db: AsyncSession = Depends(get_db)):
    ds = (await db.execute(select(RejectionDebrief).where(RejectionDebrief.student_id == st.id)
                           .order_by(RejectionDebrief.created_at.desc()))).scalars().all()
    apps = {a.id: a for a in (await db.execute(select(Application).where(Application.id.in_([d.application_id for d in ds])))).scalars()} if ds else {}
    items = [debrief.out(d, apps.get(d.application_id)) for d in ds if d.application_id in apps]
    return {"items": items, "patterns": debrief.patterns(items), "disclaimer": debrief.DISCLAIMER}


async def _rejected_app(db, st, aid) -> Application:
    a = await db.get(Application, aid)
    if not a or a.student_id != st.id:
        raise HTTPException(404, "Application not found")
    if a.status != "rejected":
        raise HTTPException(400, "Debriefs are for rejected applications")
    return a


@router.get("/student/applications/{aid}/debrief")
async def get_debrief(aid: uuid.UUID, st: Student = Depends(current_student), db: AsyncSession = Depends(get_db)):
    a = await _rejected_app(db, st, aid)
    d = (await db.execute(select(RejectionDebrief).where(RejectionDebrief.application_id == aid))).scalar_one_or_none()
    if d is None:  # rejected before debriefs existed
        d = await debrief.generate(db, a, notify_student=False)
    if d.seen_at is None:
        d.seen_at = datetime.now(UTC)
    return debrief.out(d, a)


class EmployerReasonIn(BaseModel):
    employer_reason: str | None = Field(default=None, max_length=3000)


@router.put("/student/applications/{aid}/debrief")
async def update_debrief(aid: uuid.UUID, body: EmployerReasonIn, st: Student = Depends(current_student), db: AsyncSession = Depends(get_db)):
    """Add what the employer said (or refresh after updating the profile); the debrief is worked out again."""
    a = await _rejected_app(db, st, aid)
    d = await debrief.generate(db, a, employer_reason=(body.employer_reason or "").strip() or "", notify_student=False)
    if not d.employer_reason:
        d.employer_reason = None
    return debrief.out(d, a)
