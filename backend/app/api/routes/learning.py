"""Learning page (GitHub-aware learning path) and InterviewForge single sign-on (practice area under /forge)."""
import json
import re
import secrets
import uuid
from datetime import UTC, datetime, timedelta

import httpx
import jwt
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.agents import learning, orchestrator
from app.core.config import settings
from app.core.db import get_db
from app.core.deps import current_student
from app.core.redis import get_redis
from app.models import ConnectedAccount, Job, Student
from app.services import github
from app.services.learning_catalog import BY_KEY

router = APIRouter(tags=["learning"])
EXAMPLES_TTL = 24 * 3600


@router.get("/learning")
async def learning_page(st: Student = Depends(current_student), db: AsyncSession = Depends(get_db)):
    return await learning.learning_path(db, st.id)


@router.post("/learning/analyze")
async def analyze(st: Student = Depends(current_student), db: AsyncSession = Depends(get_db)):
    acct = (await db.execute(select(ConnectedAccount).where(ConnectedAccount.user_id == st.user_id,
                                                            ConnectedAccount.provider == "github"))).scalar_one_or_none()
    if acct is None:
        raise HTTPException(400, "Connect GitHub first.")
    rid = await orchestrator.enqueue(db, "github_analysis", {"student_id": st.id}, org_id=st.org_id, user_id=st.user_id,
                                     idempotency_key=f"gh:{st.id}:{int(datetime.now(UTC).timestamp() // 60)}")
    return {"workflow_run_id": str(rid) if rid else None, "queued": bool(rid)}


@router.get("/learning/tracks/{key}/examples")
async def examples(key: str, language: str | None = None, st: Student = Depends(current_student)):
    """Real, popular open-source repositories for a track, from GitHub's search API (cached for a day)."""
    track = BY_KEY.get(key)
    if track is None:
        raise HTTPException(404, "Unknown track")
    lang = language if language and re.fullmatch(r"[A-Za-z0-9#+.\- ]{1,30}", language) else None
    q = track.example_query + (f' language:"{lang}"' if lang else "")
    cache_key = f"ghsearch:{q}"
    r = get_redis()
    if (hit := await r.get(cache_key)) is not None:
        return {"query": q, "items": json.loads(hit), "cached": True}
    try:
        items = await github.search_examples(q)
    except (httpx.HTTPError, github.GitHubError) as e:
        raise HTTPException(502, f"GitHub search is unavailable right now: {e}") from None
    if not items and lang:  # nothing in that language: fall back to the language-neutral search
        return await examples(key, None, st)
    await r.set(cache_key, json.dumps(items), ex=EXAMPLES_TTL)
    return {"query": q, "items": items, "cached": False}


# ------------------------------------------------------------------ InterviewForge
@router.get("/forge/status")
async def forge_status(st: Student = Depends(current_student)):
    return {"configured": bool(settings.forge_sso_secret), "path": settings.forge_path}


@router.post("/forge/sso")
async def forge_sso(st: Student = Depends(current_student)):
    """A 60-second, single-use token the browser hands to InterviewForge (same origin, /forge/api/auth/talentpilot),
    which signs the student in to their linked InterviewForge account. Never placed in a URL."""
    if not settings.forge_sso_secret:
        raise HTTPException(503, "The practice area (InterviewForge) is not configured on this server (FORGE_SSO_SECRET).")
    now = datetime.now(UTC)
    token = jwt.encode({"iss": "talentpilot", "aud": "interviewforge", "sub": str(st.user_id), "email": st.user.email,
                        "name": st.user.full_name, "iat": now, "exp": now + timedelta(seconds=60), "jti": secrets.token_urlsafe(16)},
                       settings.forge_sso_secret, algorithm="HS256")
    return {"token": token, "path": settings.forge_path}


@router.get("/forge/job-context/{job_id}")
async def forge_job_context(job_id: uuid.UUID, st: Student = Depends(current_student), db: AsyncSession = Depends(get_db)):
    """What InterviewForge's job-description mode needs to build a mock interview for one TalentPilot job."""
    j = await db.get(Job, job_id)
    if not j or (j.owner_org_id and not j.is_active):
        raise HTTPException(404, "Job not found")
    jd = (j.description_text or "")[:78_000]
    # Topics other students were asked at this company (from shared interview experiences), so the mock covers them.
    from app.services import playbook

    topics = await playbook.common_topics(db, j.company_name)
    if topics:
        jd += "\n\nTopics candidates were commonly asked in interviews at this company: " + ", ".join(topics) + "."
    return {"company": j.company_name[:100], "title": j.title, "jd_text": jd, "playbook_topics": topics}
