"""The student's own network (imported LinkedIn connections) and agent-drafted referral requests."""
import uuid
from datetime import UTC, datetime

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile
from pydantic import BaseModel, Field
from sqlalchemy import delete, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.agents import orchestrator, referral
from app.agents.base import AgentDisabled, RunContext
from app.core.db import get_db
from app.core.deps import current_student
from app.core.security import encrypt
from app.models import EmailAccount, EmailDraft, Job, JobMatch, NetworkContact, ReferralRequest, Student
from app.services import gmail, linkedin, mailer
from app.services.events import audit

router = APIRouter(tags=["referrals"])
MAX_IMPORT_BYTES = 5 * 1024 * 1024


def contact_out(c: NetworkContact) -> dict:
    return {"id": str(c.id), "full_name": c.full_name, "company": c.company, "position": c.position, "profile_url": c.profile_url,
            "has_email": bool(c.email_enc), "connected_on": c.connected_on.isoformat() if c.connected_on else None,
            "relationship_note": c.relationship_note, "do_not_contact": c.do_not_contact, "source": c.source}


async def _run(coro):
    try:
        return await coro
    except AgentDisabled as e:
        raise HTTPException(503, str(e)) from None
    except ValueError as e:
        raise HTTPException(400, str(e)) from None


# ------------------------------------------------------------------ network
@router.post("/network/import")
async def import_connections(file: UploadFile = File(...), st: Student = Depends(current_student), db: AsyncSession = Depends(get_db)):
    raw = await file.read(MAX_IMPORT_BYTES + 1)
    if len(raw) > MAX_IMPORT_BYTES:
        raise HTTPException(413, "That file is larger than 5 MB.")
    try:
        contacts, skipped = linkedin.parse_connections_csv(raw)
    except ValueError as e:
        raise HTTPException(400, str(e)) from None
    existing = {c.dedupe_key: c for c in (await db.execute(select(NetworkContact).where(NetworkContact.student_id == st.id))).scalars()}
    added = updated = 0
    for c in contacts:
        row = existing.get(c.dedupe_key)
        if row is None:
            db.add(NetworkContact(student_id=st.id, org_id=st.org_id, source="linkedin_export", dedupe_key=c.dedupe_key,
                                  full_name=c.full_name, company=c.company, company_norm=linkedin.norm_company(c.company) or None,
                                  position=c.position, profile_url=c.profile_url, email_enc=encrypt(c.email) if c.email else None,
                                  connected_on=c.connected_on))
            added += 1
        elif (row.company, row.position) != (c.company, c.position):
            # People change jobs: the newest export wins; the student's own notes and do-not-contact flags are kept.
            row.company, row.company_norm, row.position = c.company, linkedin.norm_company(c.company) or None, c.position
            updated += 1
    await audit(db, "network.imported", actor_user_id=st.user_id, org_id=st.org_id, added=added, updated=updated, skipped=skipped)
    total = (await db.execute(select(func.count()).select_from(NetworkContact).where(NetworkContact.student_id == st.id))).scalar_one()
    return {"added": added, "updated": updated, "skipped": skipped, "total": total}


class ContactIn(BaseModel):
    full_name: str = Field(min_length=1, max_length=200)
    company: str | None = Field(default=None, max_length=200)
    position: str | None = Field(default=None, max_length=300)
    profile_url: str | None = Field(default=None, max_length=500)
    email: str | None = Field(default=None, max_length=320, pattern=r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
    relationship_note: str | None = Field(default=None, max_length=300)


@router.post("/network/contacts")
async def add_contact(body: ContactIn, st: Student = Depends(current_student), db: AsyncSession = Depends(get_db)):
    url = linkedin._linkedin_url(body.profile_url) if body.profile_url else None
    if body.profile_url and not url:
        raise HTTPException(400, "Profile link must be a linkedin.com URL.")
    key = (url or f"{body.full_name}|{body.company or ''}").lower()[:400]
    if (await db.execute(select(NetworkContact.id).where(NetworkContact.student_id == st.id, NetworkContact.dedupe_key == key))).first():
        raise HTTPException(409, "That person is already in your network.")
    c = NetworkContact(student_id=st.id, org_id=st.org_id, source="manual", dedupe_key=key, full_name=body.full_name.strip(),
                       company=body.company, company_norm=linkedin.norm_company(body.company) or None, position=body.position,
                       profile_url=url, email_enc=encrypt(body.email) if body.email else None, relationship_note=body.relationship_note)
    db.add(c)
    await db.flush()
    return contact_out(c)


@router.get("/network/contacts")
async def list_contacts(q: str | None = None, company: str | None = None, page: int = 1, size: int = 50,
                        st: Student = Depends(current_student), db: AsyncSession = Depends(get_db)):
    size = max(1, min(size, 200))
    qy = select(NetworkContact).where(NetworkContact.student_id == st.id)
    if q:
        like = f"%{q.strip()}%"
        qy = qy.where(NetworkContact.full_name.ilike(like) | NetworkContact.company.ilike(like) | NetworkContact.position.ilike(like))
    if company:
        qy = qy.where(NetworkContact.company_norm == linkedin.norm_company(company))
    total = (await db.execute(select(func.count()).select_from(qy.subquery()))).scalar_one()
    items = (await db.execute(qy.order_by(NetworkContact.company, NetworkContact.full_name).offset((page - 1) * size).limit(size))).scalars().all()
    return {"items": [contact_out(c) for c in items], "total": total, "page": page, "size": size}


class ContactPatch(BaseModel):
    relationship_note: str | None = Field(default=None, max_length=300)
    do_not_contact: bool | None = None


async def _own_contact(db, st, cid) -> NetworkContact:
    c = await db.get(NetworkContact, cid)
    if not c or c.student_id != st.id:
        raise HTTPException(404, "Contact not found")
    return c


@router.patch("/network/contacts/{cid}")
async def update_contact(cid: uuid.UUID, body: ContactPatch, st: Student = Depends(current_student), db: AsyncSession = Depends(get_db)):
    c = await _own_contact(db, st, cid)
    for k, v in body.model_dump(exclude_unset=True).items():
        setattr(c, k, v)
    return contact_out(c)


@router.delete("/network/contacts/{cid}")
async def delete_contact(cid: uuid.UUID, st: Student = Depends(current_student), db: AsyncSession = Depends(get_db)):
    await db.delete(await _own_contact(db, st, cid))
    return {"ok": True}


@router.delete("/network/contacts")
async def delete_all_contacts(st: Student = Depends(current_student), db: AsyncSession = Depends(get_db)):
    """Remove every imported contact (and the referral requests that reference them)."""
    n = (await db.execute(delete(NetworkContact).where(NetworkContact.student_id == st.id))).rowcount
    await audit(db, "network.deleted", actor_user_id=st.user_id, org_id=st.org_id, contacts=n)
    return {"deleted": n}


@router.get("/referrals/opportunities")
async def opportunities(st: Student = Depends(current_student), db: AsyncSession = Depends(get_db)):
    """Matched jobs at companies where the student knows someone: the best places to ask for a referral."""
    companies: dict[str, list[str]] = {}
    for comp, n in (await db.execute(select(NetworkContact.company, func.count()).where(
            NetworkContact.student_id == st.id, NetworkContact.do_not_contact.is_(False), NetworkContact.company.isnot(None))
            .group_by(NetworkContact.company))).all():
        companies.setdefault(linkedin.norm_company(comp), []).append(f"{comp}:{n}")
    if not companies:
        return {"items": [], "network_imported": bool((await db.execute(select(NetworkContact.id).where(NetworkContact.student_id == st.id).limit(1))).first())}
    rows = (await db.execute(select(JobMatch, Job).join(Job, Job.id == JobMatch.job_id).where(
        JobMatch.student_id == st.id, JobMatch.recommendation != "not_suitable", JobMatch.eligible.is_(True), Job.is_active.is_(True))
        .order_by(JobMatch.overall.desc()).limit(300))).all()
    sent = {r.job_id for r in (await db.execute(select(ReferralRequest).where(ReferralRequest.student_id == st.id))).scalars()}
    out = []
    for m, j in rows:
        contacts = sum(int(x.rsplit(":", 1)[1]) for key, vals in companies.items() if linkedin.same_company(key, j.company_name) for x in vals)
        if contacts:
            out.append({"job_id": str(j.id), "title": j.title, "company": j.company_name, "location": j.location, "match": round(m.overall),
                        "recommendation": m.recommendation, "contacts": contacts, "has_request": j.id in sent})
    return {"items": out[:30], "network_imported": True}


# ------------------------------------------------------------------ referral requests
def request_out(r: ReferralRequest, c: NetworkContact | None, j: Job | None, d: EmailDraft | None = None) -> dict:
    return {"id": str(r.id), "status": r.status, "channel": r.channel, "subject": r.subject, "message": r.message,
            "reasons": r.reasons or [], "follow_ups": r.follow_ups, "follow_up_suggested": r.follow_up_at is not None and r.status == "sent",
            "sent_at": r.sent_at.isoformat() if r.sent_at else None, "approved_at": r.approved_at.isoformat() if r.approved_at else None,
            "created_at": r.created_at.isoformat(), "history": r.history or [],
            "email_status": d.status if d else None, "email_error": d.error if d else None,
            "contact": contact_out(c) if c else None,
            "job": {"id": str(j.id), "title": j.title, "company": j.company_name, "url": j.apply_url or j.url} if j else None}


async def _own_request(db, st, rid) -> ReferralRequest:
    r = await db.get(ReferralRequest, rid)
    if not r or r.student_id != st.id:
        raise HTTPException(404, "Referral request not found")
    return r


async def _full(db, r: ReferralRequest) -> dict:
    d = await db.get(EmailDraft, r.email_draft_id) if r.email_draft_id else None
    return request_out(r, await db.get(NetworkContact, r.contact_id), await db.get(Job, r.job_id), d)


@router.get("/referrals")
async def list_requests(st: Student = Depends(current_student), db: AsyncSession = Depends(get_db)):
    rs = (await db.execute(select(ReferralRequest).where(ReferralRequest.student_id == st.id).order_by(ReferralRequest.updated_at.desc()))).scalars().all()
    return [await _full(db, r) for r in rs]


class SuggestIn(BaseModel):
    job_id: uuid.UUID


@router.post("/referrals/suggest")
async def suggest(body: SuggestIn, st: Student = Depends(current_student), db: AsyncSession = Depends(get_db)):
    return await _run(referral.suggest(RunContext(db=db, org_id=st.org_id, user_id=st.user_id), student_id=st.id, job_id=body.job_id))


class DraftIn(BaseModel):
    job_id: uuid.UUID
    contact_id: uuid.UUID
    channel: str = Field(default="linkedin", pattern="^(linkedin|email)$")


@router.post("/referrals")
async def create_request(body: DraftIn, st: Student = Depends(current_student), db: AsyncSession = Depends(get_db)):
    await _own_contact(db, st, body.contact_id)
    res = await _run(referral.draft(RunContext(db=db, org_id=st.org_id, user_id=st.user_id), student_id=st.id,
                                    job_id=body.job_id, contact_id=body.contact_id, channel=body.channel))
    return await _full(db, await db.get(ReferralRequest, uuid.UUID(res["request_id"])))


class EditIn(BaseModel):
    message: str = Field(min_length=20, max_length=8000)
    subject: str | None = Field(default=None, max_length=300)


@router.patch("/referrals/{rid}")
async def edit_request(rid: uuid.UUID, body: EditIn, st: Student = Depends(current_student), db: AsyncSession = Depends(get_db)):
    r = await _own_request(db, st, rid)
    if r.status not in ("draft", "approved"):
        raise HTTPException(400, "Only unsent requests can be edited.")
    r.message, r.subject = body.message.strip(), (body.subject.strip() if body.subject else r.subject)
    # An edit after approval needs a fresh approval.
    r.status, r.approved_at = "draft", None
    r.history = [*(r.history or []), {"at": datetime.now(UTC).isoformat(), "event": "edited"}]
    return await _full(db, r)


@router.post("/referrals/{rid}/approve")
async def approve(rid: uuid.UUID, st: Student = Depends(current_student), db: AsyncSession = Depends(get_db)):
    """The student's explicit approval. LinkedIn: returns the profile link and message for the student to send.
    Email: queues the message in the approved-email outbox."""
    r = await _own_request(db, st, rid)
    if r.status != "draft":
        raise HTTPException(400, f"This request is already {r.status}.")
    c = await db.get(NetworkContact, r.contact_id)
    if c.do_not_contact:
        raise HTTPException(400, f"{c.full_name} is marked do-not-contact.")
    now = datetime.now(UTC)
    r.status, r.approved_at = "approved", now
    r.history = [*(r.history or []), {"at": now.isoformat(), "event": "approved", "message": r.message}]
    await audit(db, "referral.approved", actor_user_id=st.user_id, org_id=st.org_id, target_type="referral_request", target_id=r.id, channel=r.channel)
    if r.channel == "linkedin":
        return {"next": "send_on_linkedin", "profile_url": c.profile_url, "message": r.message, "request": await _full(db, r)}
    to = await referral.contact_email(c)
    if not to:
        raise HTTPException(400, f"There's no email address for {c.full_name}.")
    acct = (await db.execute(select(EmailAccount).where(EmailAccount.user_id == st.user_id, EmailAccount.status == "connected",
                                                        EmailAccount.allow_send.is_(True)))).scalars().first()
    if acct is None and not mailer.configured():
        r.status, r.approved_at = "draft", None
        raise HTTPException(400, "Email sending isn't set up (connect Gmail with send access, or the server needs SMTP). Send it on LinkedIn instead.")
    d = EmailDraft(org_id=st.org_id, created_by=st.user_id, account_id=acct.id if acct and gmail.SCOPE_SEND in (acct.scopes or []) else None,
                   kind="referral_request", to_addr=to, subject=r.subject or "Referral request", body=r.message,
                   status="approved", approved_by=st.user_id, approved_at=now, student_ids=[])
    db.add(d)
    await db.flush()
    r.email_draft_id = d.id
    await orchestrator.enqueue(db, "send_email", {"draft_id": d.id}, org_id=st.org_id, user_id=st.user_id, idempotency_key=f"send:{d.id}")
    return {"next": "email_queued", "request": await _full(db, r)}


class StatusIn(BaseModel):
    status: str = Field(pattern="^(sent|replied|referred|declined|cancelled)$")


ALLOWED = {"sent": {"approved"}, "replied": {"sent"}, "referred": {"sent", "replied"}, "declined": {"sent", "replied"},
           "cancelled": {"draft", "approved"}}


@router.post("/referrals/{rid}/status")
async def set_status(rid: uuid.UUID, body: StatusIn, st: Student = Depends(current_student), db: AsyncSession = Depends(get_db)):
    r = await _own_request(db, st, rid)
    if r.status not in ALLOWED[body.status]:
        raise HTTPException(400, f"Can't mark a {r.status} request as {body.status}.")
    if body.status == "sent" and r.channel != "linkedin":
        raise HTTPException(400, "Email requests are marked sent automatically when the email goes out.")
    now = datetime.now(UTC)
    r.status = body.status
    if body.status == "sent":
        r.sent_at = now
    r.history = [*(r.history or []), {"at": now.isoformat(), "event": body.status}]
    return await _full(db, r)


@router.post("/referrals/{rid}/follow-up")
async def follow_up(rid: uuid.UUID, st: Student = Depends(current_student), db: AsyncSession = Depends(get_db)):
    r = await _own_request(db, st, rid)
    if r.status != "sent":
        raise HTTPException(400, "Only sent requests can be followed up.")
    if r.follow_ups >= 1:
        raise HTTPException(400, "You've already followed up once; a second nudge rarely helps.")
    c, j = await db.get(NetworkContact, r.contact_id), await db.get(Job, r.job_id)
    prof_name = st.user.full_name
    subject, body = referral.draft_message(channel=r.channel, contact_name=c.full_name, relationship=c.relationship_note,
                                           student_name=prof_name, headline=None, skills=[], job_title=j.title,
                                           company=j.company_name, job_url=None, follow_up=True)
    r.subject, r.message, r.status, r.follow_ups, r.approved_at = subject or r.subject, body, "draft", r.follow_ups + 1, None
    r.email_draft_id = None
    r.history = [*(r.history or []), {"at": datetime.now(UTC).isoformat(), "event": "follow_up_drafted"}]
    return await _full(db, r)


@router.delete("/referrals/{rid}")
async def delete_request(rid: uuid.UUID, st: Student = Depends(current_student), db: AsyncSession = Depends(get_db)):
    r = await _own_request(db, st, rid)
    if r.status not in ("draft", "cancelled"):
        raise HTTPException(400, "Sent requests are kept as a record; mark them declined instead.")
    await db.delete(r)
    return {"ok": True}
