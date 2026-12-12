"""Academic eligibility details and the deadline radar."""
import uuid
from datetime import UTC, date, datetime, time, timedelta
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import Response
from pydantic import BaseModel, Field, model_validator
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.agents import orchestrator
from app.agents.profile_io import get_profile, profile_to_dict
from app.api.common import row
from app.core.config import settings
from app.core.db import get_db
from app.core.deps import current_student, require_role
from app.models import Job, Student, StudentDeadline
from app.services import eligibility, radar

router = APIRouter(prefix="/student", tags=["radar"], dependencies=[Depends(require_role("student"))])
MAX_DEADLINES = 300


# ------------------------------------------------------------------ academic details
class AcademicsIn(BaseModel):
    cgpa: float | None = Field(default=None, ge=0, le=10)
    ug_percentage: float | None = Field(default=None, ge=0, le=100)
    percentage_10: float | None = Field(default=None, ge=0, le=100)
    percentage_12: float | None = Field(default=None, ge=0, le=100)
    active_backlogs: int | None = Field(default=None, ge=0, le=60)
    backlog_history: int | None = Field(default=None, ge=0, le=100)
    graduation_year: int | None = Field(default=None, ge=1990, le=2040)
    branch: str | None = Field(default=None, max_length=40)
    gap_years: float | None = Field(default=None, ge=0, le=20)

    @model_validator(mode="after")
    def _check(self):
        if self.branch and self.branch not in eligibility.BRANCH_LABELS:
            raise ValueError("Unknown branch")
        if self.active_backlogs is not None and self.backlog_history is not None and self.backlog_history < self.active_backlogs:
            raise ValueError("Backlog history can't be less than your active backlogs")
        return self


async def effective_academics(db: AsyncSession, st: Student) -> dict:
    return eligibility.effective_academics(st.academics, profile_to_dict(await get_profile(db, st.id)))


@router.get("/academics")
async def get_academics(st: Student = Depends(current_student), db: AsyncSession = Depends(get_db)):
    eff = await effective_academics(db, st)
    return {"saved": st.academics or {}, "effective": {k: v for k, v in eff.items() if k != "from_resume"},
            "from_resume": eff["from_resume"], "branches": eligibility.BRANCH_LABELS}


@router.put("/academics")
async def set_academics(body: AcademicsIn, st: Student = Depends(current_student), db: AsyncSession = Depends(get_db)):
    st.academics = body.model_dump(exclude_none=True)
    await db.flush()
    # Eligibility is part of every match, so recompute them with the new details.
    await orchestrator.enqueue(db, "job_rematch", {"student_id": st.id}, org_id=st.org_id, user_id=st.user_id,
                               idempotency_key=f"rematch:academics:{st.id}:{int(datetime.now(UTC).timestamp() // 10)}")
    return await get_academics(st, db)


# ------------------------------------------------------------------ radar
@router.get("/radar")
async def get_radar(days: int = 90, st: Student = Depends(current_student), db: AsyncSession = Depends(get_db)):
    now = datetime.now(UTC)
    items = await radar.build(db, st, now=now, days=max(7, min(days, 365)))
    for it in items:
        it["bucket"] = radar.bucket(it, now)
    counts: dict[str, int] = {}
    for it in items:
        counts[it["bucket"]] = counts.get(it["bucket"], 0) + 1
    return {"items": items, "counts": counts, "now": now.isoformat(), "timezone": str(radar.TZ),
            "kinds": {k: v for k, v in radar.KIND_LABELS.items() if k not in ("closing_soon",)}}


@router.get("/radar.ics")
async def radar_ics(st: Student = Depends(current_student), db: AsyncSession = Depends(get_db)):
    items = await radar.build(db, st, days=365, past_days=0)
    return Response(radar.to_ics(items, settings.frontend_url), media_type="text/calendar; charset=utf-8",
                    headers={"Content-Disposition": 'attachment; filename="talentpilot-deadlines.ics"'})


Kind = Literal["application", "interview", "test", "drive", "offer", "joining", "document", "other"]


class DeadlineIn(BaseModel):
    title: str = Field(min_length=1, max_length=300)
    kind: Kind = "other"
    due_date: date
    due_time: time | None = None  # India time; leave out for an all-day item
    notes: str | None = Field(default=None, max_length=4000)
    link: str | None = Field(default=None, max_length=800)
    job_id: uuid.UUID | None = None


class DeadlineEdit(BaseModel):
    title: str | None = Field(default=None, min_length=1, max_length=300)
    kind: Kind | None = None
    due_date: date | None = None
    due_time: time | None = None
    all_day: bool | None = None
    notes: str | None = Field(default=None, max_length=4000)
    link: str | None = Field(default=None, max_length=800)
    done: bool | None = None


def _due(d: date, t: time | None) -> tuple[datetime, bool]:
    return (radar.end_of_day(d), True) if t is None else (datetime.combine(d, t, radar.TZ).astimezone(UTC), False)


def _link(v: str | None) -> str | None:
    v = (v or "").strip()
    if not v:
        return None
    if not (v.startswith("https://") or v.startswith("http://") or v.startswith("/")):
        raise HTTPException(422, "Links must start with https:// or http://")
    return v


def _deadline_out(d: StudentDeadline) -> dict:
    return row(d)


async def _own(db: AsyncSession, st: Student, did: uuid.UUID) -> StudentDeadline:
    d = await db.get(StudentDeadline, did)
    if not d or d.student_id != st.id:
        raise HTTPException(404, "Deadline not found")
    return d


@router.post("/deadlines")
async def add_deadline(body: DeadlineIn, st: Student = Depends(current_student), db: AsyncSession = Depends(get_db)):
    n = (await db.execute(select(func.count()).select_from(StudentDeadline).where(StudentDeadline.student_id == st.id))).scalar_one()
    if n >= MAX_DEADLINES:
        raise HTTPException(400, f"You can keep up to {MAX_DEADLINES} deadlines. Delete some old ones first.")
    if body.job_id and not await db.get(Job, body.job_id):
        raise HTTPException(404, "Job not found")
    due, all_day = _due(body.due_date, body.due_time)
    d = StudentDeadline(student_id=st.id, title=body.title.strip(), kind=body.kind, due_at=due, all_day=all_day,
                        notes=body.notes, link=_link(body.link), job_id=body.job_id)
    db.add(d)
    await db.flush()
    return _deadline_out(d)


@router.patch("/deadlines/{did}")
async def edit_deadline(did: uuid.UUID, body: DeadlineEdit, st: Student = Depends(current_student), db: AsyncSession = Depends(get_db)):
    d = await _own(db, st, did)
    f = body.model_fields_set
    if body.title is not None:
        d.title = body.title.strip()
    if body.kind is not None:
        d.kind = body.kind
    if "due_date" in f or "due_time" in f or "all_day" in f:
        local = d.due_at.astimezone(radar.TZ)
        day = body.due_date or local.date()
        t = None if body.all_day or ("due_time" in f and body.due_time is None) else (
            body.due_time or (None if d.all_day else local.time().replace(second=0, microsecond=0)))
        if body.all_day is False and t is None:
            t = time(9, 0)
        d.due_at, d.all_day = _due(day, t)
    if "notes" in f:
        d.notes = body.notes
    if "link" in f:
        d.link = _link(body.link)
    if body.done is not None:
        d.done_at = datetime.now(UTC) if body.done else None
    await db.flush()
    return _deadline_out(d)


@router.delete("/deadlines/{did}")
async def delete_deadline(did: uuid.UUID, st: Student = Depends(current_student), db: AsyncSession = Depends(get_db)):
    await db.delete(await _own(db, st, did))
    return {"ok": True}


@router.post("/radar/track-job/{job_id}")
async def track_job(job_id: uuid.UUID, st: Student = Depends(current_student), db: AsyncSession = Depends(get_db)):
    """Add a job's closing date to the radar (from the posting), so it's tracked even without an application."""
    j = await db.get(Job, job_id)
    if not j:
        raise HTTPException(404, "Job not found")
    existing = (await db.execute(select(StudentDeadline).where(StudentDeadline.student_id == st.id, StudentDeadline.job_id == job_id,
                                                               StudentDeadline.kind == "application"))).scalar_one_or_none()
    if existing:
        return _deadline_out(existing)
    if j.expires_at:
        due, all_day = j.expires_at, False
    else:
        d = radar.find_deadline(j.description_text)
        if not d:
            raise HTTPException(422, "This posting doesn't state a closing date. Add the date yourself on the deadline radar.")
        due, all_day = radar.end_of_day(d), True
    if due < datetime.now(UTC) - timedelta(days=1):
        raise HTTPException(422, "This posting's closing date has already passed.")
    dl = StudentDeadline(student_id=st.id, title=f"Apply: {j.title} at {j.company_name}"[:300], kind="application", due_at=due,
                         all_day=all_day, link=f"/student/jobs/{j.id}", job_id=j.id)
    db.add(dl)
    await db.flush()
    return _deadline_out(dl)
