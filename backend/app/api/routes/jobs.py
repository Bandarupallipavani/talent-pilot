import uuid
from datetime import UTC, datetime, timedelta

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import and_, func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.common import paginate
from app.api.routes.student import job_out
from app.core.db import get_db
from app.core.deps import Principal, get_principal
from app.models import Company, Job, JobSkill

router = APIRouter(prefix="/jobs", tags=["jobs"])


def _card(j: Job) -> dict:
    return {"id": str(j.id), "title": j.title, "company_name": j.company_name, "location": j.location, "work_mode": j.work_mode,
            "employment_type": j.employment_type, "experience_level": j.experience_level,
            "experience_min_years": j.experience_min_years, "salary_text": j.salary_text,
            "salary_min": j.salary_min, "salary_max": j.salary_max, "salary_currency": j.salary_currency,
            "posted_at": j.posted_at.isoformat() if j.posted_at else None,
            "first_seen_at": j.first_seen_at.isoformat() if j.first_seen_at else None, "source_kind": j.source_kind,
            "url": j.url, "department": j.department, "is_active": j.is_active,
            "skills": [s.skill for s in j.skills if s.importance == "required"][:8]}


@router.get("")
async def search(q: str | None = None, location: str | None = None, work_mode: str | None = None,
                 employment_type: str | None = None, experience_level: str | None = None, fresher: bool = False,
                 skill: list[str] = Query(default=[]), company: str | None = None, company_type: str | None = None,
                 source: str | None = None, posted_within_days: int | None = None, min_salary: float | None = None,
                 max_experience: float | None = None, include_inactive: bool = False, page: int = 1, size: int = 20,
                 sort: str = "recent", p: Principal = Depends(get_principal), db: AsyncSession = Depends(get_db)):
    conds = [Job.duplicate_of_id.is_(None)]
    if not include_inactive:
        conds.append(Job.is_active.is_(True))
    # Employer-posted jobs are visible to everyone once active; private drafts only to the owner org.
    conds.append(or_(Job.owner_org_id.is_(None), Job.is_active.is_(True), Job.owner_org_id == p.org_id))
    if q:
        terms = [t for t in q.split() if t][:6]
        conds.append(and_(*[or_(Job.title.ilike(f"%{t}%"), Job.company_name.ilike(f"%{t}%"), Job.department.ilike(f"%{t}%")) for t in terms]))
    if location:
        conds.append(or_(Job.location.ilike(f"%{location}%"), Job.country.ilike(f"%{location}%")))
    if work_mode:
        conds.append(Job.work_mode.in_(work_mode.split(",")))
    if employment_type:
        conds.append(Job.employment_type.in_(employment_type.split(",")))
    if experience_level:
        conds.append(Job.experience_level.in_(experience_level.split(",")))
    if fresher:
        conds.append(or_(Job.experience_min_years.is_(None), Job.experience_min_years <= 1))
        conds.append(or_(Job.experience_level.is_(None), Job.experience_level.in_(["fresher", "junior"])))
    if max_experience is not None:
        conds.append(or_(Job.experience_min_years.is_(None), Job.experience_min_years <= max_experience))
    if company:
        conds.append(Job.company_name.ilike(f"%{company}%"))
    if company_type:
        conds.append(Job.company_id.in_(select(Company.id).where(Company.company_type == company_type)))
    if source:
        conds.append(Job.source_kind == source)
    if posted_within_days:
        since = datetime.now(UTC) - timedelta(days=posted_within_days)
        conds.append(or_(Job.posted_at >= since, and_(Job.posted_at.is_(None), Job.first_seen_at >= since)))
    if min_salary:
        conds.append(Job.salary_max >= min_salary)
    for s in skill[:8]:
        conds.append(Job.id.in_(select(JobSkill.job_id).where(JobSkill.skill == s)))
    order = {"recent": Job.posted_at.desc().nulls_last(), "title": Job.title.asc()}.get(sort, Job.posted_at.desc().nulls_last())
    return await paginate(db, select(Job).where(and_(*conds)).order_by(order), page, size, mapper=_card)


@router.get("/facets")
async def facets(p: Principal = Depends(get_principal), db: AsyncSession = Depends(get_db)):
    active = [Job.is_active.is_(True), Job.duplicate_of_id.is_(None)]
    total = (await db.execute(select(func.count()).select_from(Job).where(*active))).scalar_one()
    by = {}
    for col in (Job.source_kind, Job.work_mode, Job.employment_type, Job.experience_level):
        by[col.key] = dict((await db.execute(select(col, func.count()).where(*active).group_by(col))).all())
    companies = (await db.execute(select(Job.company_name, func.count()).where(*active).group_by(Job.company_name)
                                  .order_by(func.count().desc()).limit(30))).all()
    skills = (await db.execute(select(JobSkill.skill, func.count()).join(Job).where(*active).group_by(JobSkill.skill)
                               .order_by(func.count().desc()).limit(40))).all()
    new24 = (await db.execute(select(func.count()).select_from(Job).where(*active, Job.first_seen_at >= datetime.now(UTC) - timedelta(days=1)))).scalar_one()
    return {"total_active": total, "new_last_24h": new24, **{k: {str(a): b for a, b in v.items()} for k, v in by.items()},
            "companies": [{"name": a, "count": b} for a, b in companies], "skills": [{"name": a, "count": b} for a, b in skills]}


@router.get("/startup-radar")
async def startup_radar(days: int = 14, p: Principal = Depends(get_principal), db: AsyncSession = Depends(get_db)):
    """Companies with the most new openings recently (hiring velocity) — from real discovery data."""
    since = datetime.now(UTC) - timedelta(days=days)
    rows = (await db.execute(select(Job.company_name, func.count(), func.max(Job.first_seen_at),
                                    func.count().filter(Job.experience_level.in_(["fresher", "junior"])))
                             .where(Job.is_active.is_(True), Job.duplicate_of_id.is_(None),
                                    or_(Job.posted_at >= since, and_(Job.posted_at.is_(None), Job.first_seen_at >= since)))
                             .group_by(Job.company_name).order_by(func.count().desc()).limit(25))).all()
    return [{"company": c, "new_openings": n, "latest": t.isoformat() if t else None, "entry_level_openings": int(e or 0)} for c, n, t, e in rows]


@router.get("/{job_id}")
async def get_job(job_id: uuid.UUID, p: Principal = Depends(get_principal), db: AsyncSession = Depends(get_db)):
    j = await db.get(Job, job_id)
    if not j or (j.owner_org_id and not j.is_active and j.owner_org_id != p.org_id):
        raise HTTPException(404, "Job not found")
    return job_out(j)
