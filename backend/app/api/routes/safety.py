"""Job-scam checks and the offer-letter analyzer."""
import uuid
from typing import Literal

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile
from pydantic import BaseModel, Field
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.common import row
from app.core.config import settings
from app.core.db import get_db
from app.core.deps import Principal, current_student, get_principal
from app.core.security import decrypt, encrypt
from app.models import Offer, Student
from app.services import documents, offer, scam
from app.services.events import audit

router = APIRouter(tags=["safety"])
MAX_OFFERS = 20


# ------------------------------------------------------------------ scam check
class ScamCheckIn(BaseModel):
    text: str = Field(min_length=20, max_length=30_000)
    sender: str | None = Field(default=None, max_length=320)
    company: str | None = Field(default=None, max_length=200)


@router.post("/scam/check")
async def scam_check(b: ScamCheckIn, p: Principal = Depends(get_principal)):
    """Paste a job post, recruiter message or offer and get an explained scam-risk estimate. Nothing is stored."""
    return {**scam.assess(b.text, sender=b.sender or "", company=b.company or ""), "disclaimer": scam.DISCLAIMER}


# ------------------------------------------------------------------ offers
def _out(o: Offer) -> dict:
    return row(o, exclude={"text_enc"})


async def _create(db: AsyncSession, st: Student, text: str, *, source: str, filename: str | None,
                  company: str | None, role: str | None) -> dict:
    n = (await db.execute(select(func.count()).select_from(Offer).where(Offer.student_id == st.id))).scalar_one()
    if n >= MAX_OFFERS:
        raise HTTPException(400, f"You can keep up to {MAX_OFFERS} offers. Delete one you no longer need.")
    a = offer.analyze(text, company=company, role=role)
    o = Offer(student_id=st.id, company_name=(a["company"] or "")[:200] or None, role_title=(a["role"] or "")[:200] or None,
              source=source, filename=filename, text_enc=encrypt(text), analysis=a, analyzer_version=offer.VERSION)
    db.add(o)
    await db.flush()
    await audit(db, "offer.analyzed", actor_user_id=st.user_id, org_id=st.org_id, target_type="offer", target_id=o.id)
    return _out(o)


class OfferTextIn(BaseModel):
    text: str = Field(min_length=100, max_length=60_000)
    company: str | None = Field(default=None, max_length=200)
    role: str | None = Field(default=None, max_length=200)


@router.post("/student/offers")
async def add_offer_text(b: OfferTextIn, st: Student = Depends(current_student), db: AsyncSession = Depends(get_db)):
    return await _create(db, st, b.text, source="text", filename=None, company=b.company, role=b.role)


@router.post("/student/offers/upload")
async def add_offer_file(file: UploadFile = File(...), company: str | None = Form(None, max_length=200),
                         role: str | None = Form(None, max_length=200),
                         st: Student = Depends(current_student), db: AsyncSession = Depends(get_db)):
    data = await file.read(settings.max_upload_mb * 1024 * 1024 + 1)
    if len(data) > settings.max_upload_mb * 1024 * 1024:
        raise HTTPException(413, f"File exceeds {settings.max_upload_mb} MB")
    if not data:
        raise HTTPException(400, "Empty file")
    try:
        mime = documents.sniff_mime(data, file.filename or "")
        verdict = documents.scan(data, mime)
        if not verdict.clean:
            raise documents.RejectedFile(f"The file failed the safety scan: {verdict.detail}")
        text = documents.extract_text(data, mime)
    except documents.RejectedFile as e:
        raise HTTPException(415, str(e))
    fname = (file.filename or "offer").replace("/", "_").replace("\\", "_")[:200]
    return await _create(db, st, text, source="upload", filename=fname, company=company, role=role)


@router.get("/student/offers")
async def list_offers(st: Student = Depends(current_student), db: AsyncSession = Depends(get_db)):
    os_ = (await db.execute(select(Offer).where(Offer.student_id == st.id).order_by(Offer.created_at.desc()))).scalars().all()
    for o in os_:
        await _refresh(o)
    return [_out(o) for o in os_]


async def _get(db, st, oid) -> Offer:
    o = await db.get(Offer, oid)
    if not o or o.student_id != st.id:
        raise HTTPException(404, "Offer not found")
    return o


async def _refresh(o: Offer) -> None:
    """Re-run the analysis when the rules have changed since it was stored."""
    if o.analyzer_version < offer.VERSION:
        o.analysis = offer.analyze(decrypt(o.text_enc), company=o.company_name, role=o.role_title)
        o.analyzer_version = offer.VERSION


@router.get("/student/offers/{oid}")
async def get_offer(oid: uuid.UUID, st: Student = Depends(current_student), db: AsyncSession = Depends(get_db)):
    o = await _get(db, st, oid)
    await _refresh(o)
    return _out(o)


class OfferPatch(BaseModel):
    company_name: str | None = Field(default=None, max_length=200)
    role_title: str | None = Field(default=None, max_length=200)
    status: Literal["considering", "accepted", "declined"] | None = None


@router.patch("/student/offers/{oid}")
async def update_offer(oid: uuid.UUID, b: OfferPatch, st: Student = Depends(current_student), db: AsyncSession = Depends(get_db)):
    o = await _get(db, st, oid)
    changes = b.model_dump(exclude_unset=True)
    for k, v in changes.items():
        setattr(o, k, v.strip() if isinstance(v, str) else v)
    if "company_name" in changes or "role_title" in changes:
        o.analysis = {**o.analysis, "company": o.company_name, "role": o.role_title}
    return _out(o)


@router.delete("/student/offers/{oid}")
async def delete_offer(oid: uuid.UUID, st: Student = Depends(current_student), db: AsyncSession = Depends(get_db)):
    o = await _get(db, st, oid)
    await db.delete(o)
    await audit(db, "offer.deleted", actor_user_id=st.user_id, org_id=st.org_id, target_type="offer", target_id=oid)
    return {"ok": True}
