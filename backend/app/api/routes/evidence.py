"""Verifiable skill evidence: signed badges for completed InterviewForge assessments."""
import uuid
from datetime import UTC, datetime

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.core.db import get_db
from app.core.deps import current_student
from app.models import SkillEvidence, Student
from app.services import evidence as ev
from app.services.events import audit

router = APIRouter(tags=["evidence"])
MAX_BADGES = 50


def _mine(e: SkillEvidence) -> dict:
    return {**ev.public_view(e), "forge_session_id": e.forge_session_id, "shared_with_employers": e.shared_with_employers,
            "created_at": e.created_at.isoformat()}


async def _issued(db, st) -> list[SkillEvidence]:
    return list((await db.execute(select(SkillEvidence).where(SkillEvidence.student_id == st.id)
                                  .order_by(SkillEvidence.created_at.desc()))).scalars().all())


@router.get("/student/evidence")
async def my_evidence(st: Student = Depends(current_student), db: AsyncSession = Depends(get_db)):
    issued = await _issued(db, st)
    out = {"configured": bool(settings.forge_sso_secret), "reachable": False, "linked": False, "available": [],
           "issued": [_mine(e) for e in issued]}
    if not out["configured"]:
        return out
    res = await ev.fetch_sessions(st.user_id)
    if res is None:
        return out
    have = {e.forge_session_id for e in issued}
    out.update(reachable=True, linked=bool(res.get("linked")),
               available=[{**s, "title": ev.title_for(s)} for s in res.get("sessions", []) if str(s["id"]) not in have])
    return out


class IssueIn(BaseModel):
    session_id: str = Field(min_length=1, max_length=64, pattern=r"^[0-9a-fA-F-]{1,64}$")


@router.post("/student/evidence")
async def issue(b: IssueIn, st: Student = Depends(current_student), db: AsyncSession = Depends(get_db)):
    issued = await _issued(db, st)
    if any(e.forge_session_id == b.session_id for e in issued):
        raise HTTPException(409, "You already have a badge for this result")
    if len(issued) >= MAX_BADGES:
        raise HTTPException(400, f"You can keep up to {MAX_BADGES} badges. Revoke ones you no longer need.")
    # Re-fetch the one session from InterviewForge: the numbers on a badge never come from the browser.
    res = await ev.fetch_sessions(st.user_id, b.session_id)
    if res is None:
        raise HTTPException(503, "The practice area (InterviewForge) can't be reached right now. Try again shortly.")
    s = next((x for x in res.get("sessions", []) if str(x["id"]) == b.session_id), None)
    if s is None:
        raise HTTPException(404, "That result isn't available for a badge (only completed, scored assessments are).")
    e = SkillEvidence(id=uuid.uuid4(), student_id=st.id, forge_session_id=b.session_id, payload={}, signature="", key_id=ev.key_id())
    e.payload = ev.build_payload(e.id, st.user.full_name, s, datetime.now(UTC))
    e.signature = ev.sign(e.payload)
    db.add(e)
    await db.flush()
    await audit(db, "evidence.issued", actor_user_id=st.user_id, org_id=st.org_id, target_type="skill_evidence", target_id=e.id)
    return _mine(e)


async def _get(db, st, eid) -> SkillEvidence:
    e = await db.get(SkillEvidence, eid)
    if not e or e.student_id != st.id:
        raise HTTPException(404, "Badge not found")
    return e


class SharePatch(BaseModel):
    shared_with_employers: bool


@router.patch("/student/evidence/{eid}")
async def set_sharing(eid: uuid.UUID, b: SharePatch, st: Student = Depends(current_student), db: AsyncSession = Depends(get_db)):
    e = await _get(db, st, eid)
    if e.revoked_at and b.shared_with_employers:
        raise HTTPException(400, "A revoked badge can't be shared")
    e.shared_with_employers = b.shared_with_employers
    return _mine(e)


@router.post("/student/evidence/{eid}/revoke")
async def revoke(eid: uuid.UUID, st: Student = Depends(current_student), db: AsyncSession = Depends(get_db)):
    e = await _get(db, st, eid)
    if not e.revoked_at:
        e.revoked_at = datetime.now(UTC)
        e.shared_with_employers = False
        await audit(db, "evidence.revoked", actor_user_id=st.user_id, org_id=st.org_id, target_type="skill_evidence", target_id=e.id)
    return _mine(e)


# ------------------------------------------------------------------ public verification
@router.get("/evidence/verify/{eid}")
async def verify(eid: uuid.UUID, db: AsyncSession = Depends(get_db)):
    """Public: anyone with the link can check a badge. Revoked badges say so instead of showing the result."""
    e = await db.get(SkillEvidence, eid)
    if not e:
        raise HTTPException(404, "No badge with this ID")
    v = ev.public_view(e)
    if v["revoked"]:
        return {"id": v["id"], "status": "revoked", "revoked": True, "revoked_at": v["revoked_at"]}
    return v


@router.get("/evidence/public-key")
async def public_key():
    return {"algorithm": "Ed25519", "key_id": ev.key_id(), "public_key_pem": ev.public_key_pem(),
            "public_key_b64url": ev._b64(ev.public_key_raw()),
            "how_to_verify": "Verify the Ed25519 signature (base64url) over the payload serialized as UTF-8 JSON with keys "
                             "sorted and no whitespace (separators ',' and ':')."}


async def shared_for_employer(db: AsyncSession, student_id) -> list[dict]:
    """Badges a student chose to share, for an employer who can already see the candidate (consent checked by caller)."""
    es = (await db.execute(select(SkillEvidence).where(SkillEvidence.student_id == student_id, SkillEvidence.shared_with_employers.is_(True),
                                                       SkillEvidence.revoked_at.is_(None))
                           .order_by(SkillEvidence.created_at.desc()))).scalars().all()
    return [ev.public_view(e) for e in es]
