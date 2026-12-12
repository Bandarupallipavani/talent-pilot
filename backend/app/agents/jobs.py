"""Agent 2 — Intelligent Job Discovery; Agent 3 — Job Description Intelligence (incl. job matching)."""
import asyncio
import re
import uuid
from datetime import UTC, datetime, timedelta

from sqlalchemy import and_, func, inspect, or_, select, update
from sqlalchemy.dialects.postgresql import insert as pg_insert
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import defer
from sqlalchemy.orm.attributes import set_committed_value

from app.agents.base import AgentSpec, RunContext, action, llm_allowed, register
from app.agents.profile_io import candidate_facts, get_profile, profile_to_dict
from app.models import Company, Job, JobMatch, JobRequirement, JobSkill, JobSource, Student
from app.services import embeddings, llm
from app.services import skills_taxonomy as tax
from app.services.events import usage
from app.services.jd_analyzer import ANALYZER_VERSION, analyze_job
from app.services.matching import RequirementFacts, match
from app.services.sources.base import RawJob, SourceNotConfigured
from app.services.sources.connectors import FETCHERS
from app.services.text import employment_type, job_function, seniority_from_title, sha256, work_mode

DISCOVERY = register(AgentSpec(
    key="job_discovery", name="Intelligent Job Discovery Agent",
    description="Collects jobs from authorized sources (official employer ATS boards and licensed job APIs), "
                "verifies companies, removes duplicates and detects expired vacancies.",
    tools=["greenhouse_job_board_api", "lever_postings_api", "remotive_api", "arbeitnow_api", "linkedin_partner_api",
           "dedupe", "expiry_detection"],
    permissions=["jobs:write", "companies:write"],
))
JD = register(AgentSpec(
    key="jd_intelligence", name="Job Description Intelligence Agent",
    description="Extracts required/preferred skills, education, experience, certifications, eligibility and ATS "
                "keywords from each job, and scores job fit for each candidate with explanations.",
    tools=["jd_section_parser", "skill_taxonomy", "local_embeddings", "pgvector_search", "explainable_matcher", "llm_extraction"],
    permissions=["jobs:read", "profile:read", "matches:write"],
))


def _norm(s: str | None) -> str:
    return re.sub(r"[^a-z0-9]+", " ", (s or "").lower()).strip()


def _norm_company(s: str) -> str:
    s = _norm(s)
    s = re.sub(r"\b(inc|llc|ltd|limited|pvt|private|gmbh|corp|corporation|co|technologies|technology)\b", "", s)
    return re.sub(r"\s+", " ", s).strip()


async def _company(db: AsyncSession, name: str, careers_url: str | None, verified: bool) -> uuid.UUID:
    nn = _norm_company(name) or _norm(name) or "unknown"
    row = (await db.execute(select(Company).where(Company.normalized_name == nn, Company.owner_org_id.is_(None)))).scalar_one_or_none()
    if row:
        if verified and row.verification == "unverified":
            row.verification = "ats_board"
        if careers_url and not row.careers_url:
            row.careers_url = careers_url
        return row.id
    c = Company(name=name[:200], normalized_name=nn, careers_url=careers_url,
                verification="ats_board" if verified else "unverified", company_type="unknown")
    db.add(c)
    await db.flush()
    return c.id


@action("job_discovery", "sync_source")
async def sync_source(ctx: RunContext, source_id, force: bool = False) -> dict:
    db = ctx.db
    src = await db.get(JobSource, source_id)
    if src is None:
        raise ValueError("source not found")
    now = datetime.now(UTC)
    if not force and src.last_run_at and now - src.last_run_at < timedelta(minutes=src.min_interval_minutes):
        return {"skipped": "min_interval", "next_allowed": (src.last_run_at + timedelta(minutes=src.min_interval_minutes)).isoformat()}
    fetch = FETCHERS[src.kind]
    try:
        raws: list[RawJob] = await fetch(src.identifier)
    except SourceNotConfigured as e:
        src.last_status, src.last_error, src.last_run_at = "not_configured", str(e), now
        return {"status": "not_configured"}
    except Exception as e:
        src.last_status, src.last_error, src.last_run_at = "error", f"{type(e).__name__}: {e}"[:1000], now
        raise
    verified = src.kind in ("greenhouse", "lever")
    new_ids, updated = [], 0
    company_cache: dict[str, uuid.UUID] = {}
    for r in raws:
        if not r.title or not r.url:
            continue
        cname = src.display_name if verified else (r.company_name or "Unknown")
        if cname not in company_cache:
            company_cache[cname] = await _company(db, cname, r.company_careers_url, verified)
        level = seniority_from_title(r.title)
        values = dict(
            source_id=src.id, source_kind=src.kind, external_id=r.external_id[:200], company_id=company_cache[cname],
            company_name=cname[:200], title=r.title[:300], department=(r.department or "")[:200] or None,
            location=(r.location or "")[:300] or None, country=r.country, work_mode=work_mode(r.location, r.description_text, r.work_mode_hint),
            employment_type=r.employment_type_hint or employment_type(r.title, r.description_text),
            experience_level=level, salary_min=r.salary_min, salary_max=r.salary_max, salary_currency=r.salary_currency,
            salary_text=r.salary_text, description_text=r.description_text[:60000], url=r.url[:800],
            apply_url=(r.apply_url or r.url)[:800], posted_at=r.posted_at, last_seen_at=now, is_active=True,
            content_hash=sha256(f"{_norm_company(cname)}|{_norm(r.title)}|{_norm(r.location)}"), tags=r.tags,
        )
        stmt = pg_insert(Job).values(id=uuid.uuid4(), first_seen_at=now, created_at=now, updated_at=now, **values)
        stmt = stmt.on_conflict_do_update(
            constraint="uq_job_source_external",
            set_={k: stmt.excluded[k] for k in ("title", "location", "description_text", "last_seen_at", "is_active",
                                                 "apply_url", "salary_min", "salary_max", "salary_text", "updated_at")},
        ).returning(Job.id, Job.first_seen_at)
        jid, first_seen = (await db.execute(stmt)).one()
        if first_seen == now:
            new_ids.append(jid)
        else:
            updated += 1
    # Expired: jobs from this source not present in this fetch.
    expired = (await db.execute(
        update(Job).where(Job.source_id == src.id, Job.is_active.is_(True), Job.last_seen_at < now)
        .values(is_active=False, expires_at=now).returning(Job.id))).scalars().all()
    # Cross-source duplicates: same company+title+location already active from another source.
    dupes = 0
    if new_ids:
        older = Job.__table__.alias("older")
        res = await db.execute(
            update(Job).where(Job.id.in_(new_ids), Job.content_hash == older.c.content_hash, older.c.id != Job.id,
                              older.c.is_active.is_(True), older.c.first_seen_at < now, older.c.duplicate_of_id.is_(None))
            .values(duplicate_of_id=older.c.id).returning(Job.id))
        dupes = len(res.scalars().all())
    src.last_run_at, src.last_status, src.last_error = now, "ok", None
    src.last_stats = {"fetched": len(raws), "new": len(new_ids), "updated": updated, "expired": len(expired), "duplicates": dupes}
    await usage(db, "job_source", agent=DISCOVERY.key, units=len(raws))
    await db.flush()
    return {"status": "ok", **src.last_stats, "new_ids": [str(i) for i in new_ids]}


JD_SCHEMA = {
    "type": "object",
    "properties": {
        "required_skills": {"type": "array", "items": {"type": "string"}},
        "preferred_skills": {"type": "array", "items": {"type": "string"}},
        "min_years_experience": {"type": ["number", "null"]},
        "min_degree": {"type": ["string", "null"], "enum": ["diploma", "bachelor", "master", "phd", None]},
        "eligibility": {"type": "array", "items": {"type": "string"}},
    },
}


@action("jd_intelligence", "analyze_jobs")
async def analyze_jobs(ctx: RunContext, job_ids: list, use_llm: bool = False) -> dict:
    db = ctx.db
    jobs = (await db.execute(select(Job).where(Job.id.in_(job_ids)))).scalars().all()
    allow_llm = use_llm and await llm_allowed(db, JD.key)
    # Only (re)embed new or changed postings; a re-analysis after an analyzer upgrade keeps the existing vector.
    to_embed = [j for j in jobs if j.embedding is None or j.analyzed_at is None]
    vecs = await embeddings.embed([embeddings.job_text(j.title, j.description_text) for j in to_embed]) if to_embed else []
    vec_by_id = {j.id: v for j, v in zip(to_embed, vecs or [], strict=False)}
    # Replace every analyzed job's skills in two statements, not a delete and inserts per job.
    if jobs:
        await db.execute(JobSkill.__table__.delete().where(JobSkill.job_id.in_([j.id for j in jobs])))
    skill_rows: list[dict] = []
    for j in jobs:
        await asyncio.sleep(0)  # rule-based analysis is CPU-bound; yield so other workflows on this loop progress
        a = analyze_job(j.title, j.description_text)
        method = "rules"
        if allow_llm:
            try:
                res = await llm.structured(
                    "You analyze job postings and extract requirements exactly as stated. Do not infer requirements "
                    "that are not written.", f"Job title: {j.title}\n\n" + llm.wrap_untrusted("job_posting", j.description_text, 30000),
                    JD_SCHEMA, effort="low")
                ctx.used_llm(res)
                method = "hybrid"
                low = j.description_text.lower()
                for s in res.data.get("required_skills", []):
                    n = tax.normalize_skill(s)
                    if n not in a["required_skills"] and s.lower() in low:
                        a["required_skills"].append(n)
                for s in res.data.get("preferred_skills", []):
                    n = tax.normalize_skill(s)
                    if n not in a["required_skills"] + a["preferred_skills"] and s.lower() in low:
                        a["preferred_skills"].append(n)
                if a["experience"]["min_years"] is None and res.data.get("min_years_experience") is not None:
                    a["experience"]["min_years"] = res.data["min_years_experience"]
                a["eligibility"] = list(dict.fromkeys(a["eligibility"] + res.data.get("eligibility", [])))[:12]
                await usage(db, "llm", agent=JD.key, input_tokens=res.input_tokens, output_tokens=res.output_tokens)
            except llm.LLMUnavailable:
                pass
        req = j.requirement or JobRequirement(job_id=j.id)
        req.education, req.experience = a["education"], a["experience"]
        req.responsibilities, req.certifications = a["responsibilities"], a["certifications"]
        req.eligibility, req.keywords, req.method = a["eligibility"], a["keywords"], method
        req.academic_criteria = a["academic_criteria"]
        if j.requirement is None:
            db.add(req)
        seen: set[str] = set()
        for s, imp in [(s, "required") for s in a["required_skills"]] + [(s, "preferred") for s in a["preferred_skills"]]:
            if s[:100] not in seen:  # (job_id, skill) is unique
                seen.add(s[:100])
                skill_rows.append({"id": uuid.uuid4(), "job_id": j.id, "skill": s[:100], "importance": imp,
                                   "mentions": a["skill_mentions"].get(s, 1)})
        j.experience_min_years, j.experience_max_years = a["experience"]["min_years"], a["experience"]["max_years"]
        j.experience_level = a["experience_level"] or j.experience_level
        if j.id in vec_by_id:
            j.embedding = vec_by_id[j.id]
        j.analyzed_at = datetime.now(UTC)
        j.analyzer_version = ANALYZER_VERSION
    for k in range(0, len(skill_rows), 3000):
        await db.execute(pg_insert(JobSkill).values(skill_rows[k:k + 3000]))
    await db.flush()
    # The jobs' `skills` collections were loaded before the rewrite: point them at the new rows (one query), so code
    # that matches right after analysis in this session sees current skills without a lazy load.
    if jobs:
        fresh: dict = {j.id: [] for j in jobs}
        for s in (await db.execute(select(JobSkill).where(JobSkill.job_id.in_(list(fresh))))).scalars():
            fresh[s.job_id].append(s)
        for j in jobs:
            set_committed_value(j, "skills", fresh[j.id])
    return {"analyzed": len(jobs)}


def requirement_from_job(j: Job) -> RequirementFacts:
    req = j.requirement
    return RequirementFacts(
        title=j.title, required_skills=[s.skill for s in j.skills if s.importance == "required"],
        preferred_skills=[s.skill for s in j.skills if s.importance == "preferred"],
        min_degree=(req.education or {}).get("min_level") if req else None,
        fields=(req.education or {}).get("fields", []) if req else [],
        equivalent_experience_ok=bool((req.education or {}).get("equivalent_experience_ok")) if req else False,
        min_years=j.experience_min_years, max_years=j.experience_max_years, location=j.location,
        work_mode=j.work_mode, employment_type=j.employment_type, embedding=j.embedding,
        seniority=seniority_from_title(j.title), function=job_function(j.title),
        academic=(req.academic_criteria or {}) if req else {},
    )


def _pref_filters(prefs: dict):
    conds = [Job.is_active.is_(True), Job.duplicate_of_id.is_(None), Job.analyzed_at.is_not(None)]
    if prefs.get("employment_types"):
        conds.append(Job.employment_type.in_(prefs["employment_types"]))
    if prefs.get("work_modes"):
        conds.append(Job.work_mode.in_(prefs["work_modes"]))
    if prefs.get("posted_within_days"):
        conds.append(or_(Job.posted_at.is_(None), Job.posted_at >= datetime.now(UTC) - timedelta(days=int(prefs["posted_within_days"]))))
    if prefs.get("experience_level") == "fresher":
        conds.append(or_(Job.experience_min_years.is_(None), Job.experience_min_years <= 1))
        conds.append(or_(Job.experience_level.is_(None), Job.experience_level.in_(["fresher", "junior"])))
    locs = [loc for loc in prefs.get("locations") or [] if loc]
    if locs:
        conds.append(or_(Job.work_mode == "remote", *[Job.location.ilike(f"%{loc}%") for loc in locs]))
    return conds


@action("jd_intelligence", "match_student")
async def match_student(ctx: RunContext, student_id, job_ids: list | None = None, limit: int = 300) -> dict:
    """Score a student against jobs (given ids, or best semantic candidates under their preferences)."""
    db = ctx.db
    student = await db.get(Student, student_id)
    prof = await get_profile(db, student_id)
    if not prof:
        return {"matched": 0, "reason": "no profile"}
    pd = profile_to_dict(prof)
    prefs = student.preferences or {}
    cf = candidate_facts(pd, prefs, prof.embedding, academics=student.academics)
    q = select(Job)
    if job_ids:
        q = q.where(Job.id.in_(job_ids), Job.analyzed_at.is_not(None))
    else:
        q = q.where(and_(*_pref_filters(prefs)))
        titles = [t for t in prefs.get("titles") or [] if t]
        if prof.embedding is not None:
            q = q.order_by(Job.embedding.cosine_distance(prof.embedding))
        if titles:
            title_q = q.where(or_(*[Job.title.ilike(f"%{t}%") for t in titles])).limit(limit // 2)
            title_ids = (await db.execute(title_q.with_only_columns(Job.id))).scalars().all()
            q = q.limit(limit)
            sem_ids = (await db.execute(q.with_only_columns(Job.id))).scalars().all()
            q = select(Job).where(Job.id.in_(list(dict.fromkeys([*title_ids, *sem_ids]))))
        else:
            q = q.limit(limit)
    # Matching never reads the posting text (often tens of KB each), so don't fetch it. Jobs this query brings into the
    # session are detached again below, so later code in the same session (e.g. the monitor building alerts) loads
    # complete rows instead of tripping over the deferred column; jobs the caller already had are left as they were.
    known = set(db.identity_map.keys())
    jobs = (await db.execute(q.options(defer(Job.description_text), defer(Job.tags)))).scalars().unique().all()
    now = datetime.now(UTC)
    rows = []
    for i, j in enumerate(jobs):
        if i % 50 == 49:
            await asyncio.sleep(0)  # scoring is CPU-bound; let other workflows on this loop progress
        m = match(cf, requirement_from_job(j))
        rows.append({"id": uuid.uuid4(), "student_id": student_id, "job_id": j.id, "created_at": now, "updated_at": now,
                     **{k: m[k] for k in MATCH_FIELDS}})
    for j in jobs:
        if inspect(j).identity_key not in known:
            db.expunge(j)
    # One batched upsert (Core executemany, which the driver pipelines) instead of a statement per job.
    if rows:
        await db.flush()
        await db.execute(_MATCH_UPSERT, rows)
    return {"matched": len(rows)}


MATCH_FIELDS = ("overall", "skills_score", "education_score", "experience_score", "semantic_score", "preference_score",
                "matched_skills", "missing_required", "missing_preferred", "mandatory_gaps", "eligible", "recommendation",
                "explanation")
_ins = pg_insert(JobMatch.__table__)
_MATCH_UPSERT = _ins.on_conflict_do_update(
    index_elements=["student_id", "job_id"],
    set_={**{f: _ins.excluded[f] for f in MATCH_FIELDS}, "updated_at": _ins.excluded.updated_at})


async def jobs_needing_analysis(db: AsyncSession, limit: int = 500) -> list[uuid.UUID]:
    """New/changed postings, plus postings analyzed by an older analyzer version."""
    return (await db.execute(select(Job.id).where(
        Job.is_active.is_(True), or_(Job.analyzed_at.is_(None), Job.analyzer_version < ANALYZER_VERSION))
        .order_by(Job.analyzed_at.is_not(None), Job.first_seen_at.desc()).limit(limit))).scalars().all()


async def source_counts(db: AsyncSession) -> dict:
    rows = (await db.execute(select(Job.source_kind, func.count()).where(Job.is_active.is_(True)).group_by(Job.source_kind))).all()
    return dict(rows)
