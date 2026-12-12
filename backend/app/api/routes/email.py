import uuid
from datetime import UTC, datetime, timedelta

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import RedirectResponse
from pydantic import BaseModel, Field
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.agents import orchestrator
from app.agents.email_intel import process_message
from app.agents.base import RunContext
from app.api.common import paginate, row, rows
from app.core.config import settings
from app.core.db import get_db
from app.core.deps import Principal, get_principal
from app.core.redis import get_redis
from app.core.security import encrypt, random_token
from app.models import EmailAccount, EmailDraft, EmailMessage, EmailTemplate, HiringRequirement, User
from app.services import email_classifier as ec
from app.services import gmail, mailer, scam
from app.services.events import audit

router = APIRouter(prefix="/email", tags=["email"])


def _scope(p: Principal):
    """Students see only their own mailbox; agency/employer users share their organization's mailboxes."""
    if p.role == "student":
        return EmailAccount.user_id == p.id
    return EmailAccount.org_id == p.org_id


@router.get("/status")
async def status(p: Principal = Depends(get_principal)):
    return {"gmail_configured": gmail.configured(), "smtp_configured": mailer.configured(),
            "notes": [] if gmail.configured() else ["Gmail integration requires GOOGLE_CLIENT_ID/GOOGLE_CLIENT_SECRET and Google OAuth verification for restricted scopes."]
            + ([] if mailer.configured() else ["Outbound email requires SMTP_HOST (or a connected Gmail account with send permission)."]),
            "categories": ec.CATEGORY_LABELS}


@router.get("/accounts")
async def accounts(p: Principal = Depends(get_principal), db: AsyncSession = Depends(get_db)):
    return rows((await db.execute(select(EmailAccount).where(_scope(p)))).scalars().all())


@router.get("/oauth/google/start")
async def oauth_start(allow_send: bool = False, p: Principal = Depends(get_principal)):
    if not gmail.configured():
        raise HTTPException(503, "Gmail integration is not configured on this server (GOOGLE_CLIENT_ID / GOOGLE_CLIENT_SECRET).")
    state = random_token(24)
    await get_redis().set(f"oauth:{state}", f"{p.id}|{int(allow_send)}", ex=600)  # CSRF-safe state bound to the user
    return {"auth_url": gmail.auth_url(state, allow_send)}


@router.get("/oauth/google/callback")
async def oauth_callback(code: str | None = None, state: str | None = None, error: str | None = None, db: AsyncSession = Depends(get_db)):
    dest = f"{settings.frontend_url}/inbox"
    if error or not code or not state:
        return RedirectResponse(f"{dest}?gmail=error")
    bound = await get_redis().getdel(f"oauth:{state}")
    if not bound:
        return RedirectResponse(f"{dest}?gmail=expired")
    uid, allow_send = bound.split("|")
    user = await db.get(User, uuid.UUID(uid))
    try:
        tok = await gmail.exchange_code(code)
    except Exception:
        return RedirectResponse(f"{dest}?gmail=error")
    acct = (await db.execute(select(EmailAccount).where(EmailAccount.user_id == user.id, EmailAccount.email == tok["email"]))).scalar_one_or_none()
    if acct is None:
        acct = EmailAccount(user_id=user.id, org_id=user.org_id, email=tok["email"])
        db.add(acct)
    acct.access_token_enc = encrypt(tok["access_token"])
    if tok.get("refresh_token"):
        acct.refresh_token_enc = encrypt(tok["refresh_token"])
    acct.token_expires_at = datetime.now(UTC) + timedelta(seconds=int(tok["expires_in"]))
    acct.scopes, acct.status, acct.allow_send = tok["scopes"], "connected", gmail.SCOPE_SEND in tok["scopes"]
    await db.flush()
    await audit(db, "gmail.connected", actor_user_id=user.id, org_id=user.org_id, target_type="email_account", target_id=acct.id,
                send=acct.allow_send)
    await orchestrator.enqueue(db, "email_sync", {"account_id": acct.id, "days": 30}, org_id=user.org_id, user_id=user.id,
                               idempotency_key=f"esync:{acct.id}:{int(datetime.now(UTC).timestamp() // 60)}")
    return RedirectResponse(f"{dest}?gmail=connected")


async def _acct(db, p, aid) -> EmailAccount:
    a = await db.get(EmailAccount, aid)
    if not a or (p.role == "student" and a.user_id != p.id) or (p.role != "student" and a.org_id != p.org_id):
        raise HTTPException(404, "Account not found")
    return a


@router.post("/accounts/{aid}/sync")
async def sync(aid: uuid.UUID, p: Principal = Depends(get_principal), db: AsyncSession = Depends(get_db)):
    a = await _acct(db, p, aid)
    rid = await orchestrator.enqueue(db, "email_sync", {"account_id": a.id}, org_id=a.org_id, user_id=p.id,
                                     idempotency_key=f"esync:{a.id}:{int(datetime.now(UTC).timestamp() // 60)}")
    return {"queued": bool(rid)}


@router.delete("/accounts/{aid}")
async def disconnect(aid: uuid.UUID, purge: bool = False, p: Principal = Depends(get_principal), db: AsyncSession = Depends(get_db)):
    a = await _acct(db, p, aid)
    a.access_token_enc = a.refresh_token_enc = None
    a.status = "revoked"
    if purge:
        await db.delete(a)
    await audit(db, "gmail.disconnected", actor_user_id=p.id, org_id=p.org_id, target_type="email_account", target_id=aid, purge=purge)
    return {"ok": True, "note": "Also remove TalentPilot's access at https://myaccount.google.com/permissions"}


def _msg_scope(p: Principal):
    return EmailMessage.account_id.in_(select(EmailAccount.id).where(_scope(p)))


@router.get("/messages")
async def messages(category: str | None = None, recruitment_only: bool = True, q: str | None = None, page: int = 1, size: int = 30,
                   p: Principal = Depends(get_principal), db: AsyncSession = Depends(get_db)):
    qy = select(EmailMessage).where(_msg_scope(p))
    if recruitment_only:
        qy = qy.where(EmailMessage.is_recruitment.is_(True))
    if category:
        qy = qy.where(EmailMessage.category == category)
    if q:
        qy = qy.where(EmailMessage.subject.ilike(f"%{q}%") | EmailMessage.from_addr.ilike(f"%{q}%"))
    res = await paginate(db, qy.order_by(EmailMessage.received_at.desc()), page, size,
                         mapper=lambda m: row(m, exclude={"body_text"}, include={"scam_check": _scam(m)}))
    res["counts"] = dict((await db.execute(select(EmailMessage.category, func.count()).where(_msg_scope(p)).group_by(EmailMessage.category))).all())
    return res


@router.get("/messages/{mid}")
async def message(mid: uuid.UUID, p: Principal = Depends(get_principal), db: AsyncSession = Depends(get_db)):
    m = await db.get(EmailMessage, mid)
    if not m or not (await db.execute(select(EmailAccount.id).where(EmailAccount.id == m.account_id, _scope(p)))).scalar_one_or_none():
        raise HTTPException(404, "Message not found")
    m.is_read = True
    thread = (await db.execute(select(EmailMessage).where(EmailMessage.thread_id == m.thread_id, EmailMessage.account_id == m.account_id)
                               .order_by(EmailMessage.received_at))).scalars().all() if m.thread_id else [m]
    return {**row(m), "scam_check": _scam(m), "thread": rows(thread, exclude={"body_text"})}


def _scam(m: EmailMessage) -> dict | None:
    """Scam-risk check for recruitment mail (computed on read, so it always uses the current rules)."""
    if not m.is_recruitment:
        return None
    return scam.assess(m.body_text or m.snippet or "", sender=m.from_addr or "", title=m.subject or "")


class ManualEmailIn(BaseModel):
    """Paste an email (e.g. forwarded requirement) when Gmail isn't connected."""
    from_addr: str = Field(max_length=400)
    subject: str = Field(max_length=1000)
    body: str = Field(max_length=50000)


@router.post("/messages/import")
async def import_message(body: ManualEmailIn, p: Principal = Depends(get_principal), db: AsyncSession = Depends(get_db)):
    acct = (await db.execute(select(EmailAccount).where(EmailAccount.user_id == p.id, EmailAccount.provider == "manual"))).scalar_one_or_none()
    if acct is None:
        acct = EmailAccount(user_id=p.id, org_id=p.org_id, provider="manual", email=f"manual-import+{p.id.hex[:8]}", status="connected")
        db.add(acct)
        await db.flush()
    raw = {"id": uuid.uuid4().hex, "thread_id": None, "from": body.from_addr, "to": None, "subject": body.subject,
           "snippet": body.body[:200], "body": body.body, "received_at": datetime.now(UTC)}
    m = await process_message(RunContext(db=db, org_id=p.org_id, user_id=p.id), acct, raw)
    return row(m)


@router.post("/messages/{mid}/draft-reply")
async def draft_reply(mid: uuid.UUID, p: Principal = Depends(get_principal), db: AsyncSession = Depends(get_db)):
    m = await db.get(EmailMessage, mid)
    if not m or not (await db.execute(select(EmailAccount.id).where(EmailAccount.id == m.account_id, _scope(p)))).scalar_one_or_none():
        raise HTTPException(404, "Message not found")
    name = m.from_addr.split("<")[0].strip().strip('"') or "there"
    res = ec.draft_reply(m.category, name, m.extracted or {}, p.user.full_name)
    if not res:
        raise HTTPException(400, "No reply template for this email category; write a reply manually")
    subj, body = res
    d = EmailDraft(org_id=p.org_id, created_by=p.id, account_id=m.account_id, kind="reply", to_addr=gmail.sender_email(m.from_addr),
                   subject=("Re: " + m.subject)[:500] if m.subject else subj, body=body, in_reply_to_message_id=m.id,
                   status="pending_approval", hr_contact_id=m.hr_contact_id)
    db.add(d)
    await db.flush()
    return row(d)


@router.post("/messages/{mid}/to-requirement")
async def to_requirement(mid: uuid.UUID, p: Principal = Depends(get_principal), db: AsyncSession = Depends(get_db)):
    if p.role not in ("agency_admin", "recruiter", "super_admin"):
        raise HTTPException(403, "Agency only")
    m = await db.get(EmailMessage, mid)
    if not m or m.org_id != p.org_id:
        raise HTTPException(404, "Message not found")
    from app.agents.recruiting import extract_requirement

    ex = (m.extracted or {}).get("requirement") or extract_requirement(m.subject, m.body_text or "")
    r = HiringRequirement(org_id=p.org_id, created_by=p.id, title=((m.extracted or {}).get("role") or m.subject)[:300],
                          raw_text=m.body_text or "", source="email", source_email_id=m.id, hr_contact_id=m.hr_contact_id,
                          status="draft", **{k: v for k, v in ex.items() if k in {
                              "required_skills", "preferred_skills", "min_degree", "fields_of_study", "min_experience_years",
                              "max_experience_years", "certifications", "locations", "work_mode", "openings", "salary_text", "other_criteria"}})
    db.add(r)
    await db.flush()
    return row(r)


# ------------------------------------------------------------------ drafts & approval
def _draft_scope(p: Principal):
    return (EmailDraft.created_by == p.id) if p.role == "student" else (EmailDraft.org_id == p.org_id)


@router.get("/drafts")
async def drafts(status: str | None = None, p: Principal = Depends(get_principal), db: AsyncSession = Depends(get_db)):
    q = select(EmailDraft).where(_draft_scope(p))
    if status:
        q = q.where(EmailDraft.status == status)
    return rows((await db.execute(q.order_by(EmailDraft.created_at.desc()).limit(200))).scalars().all())


async def _draft(db, p, did) -> EmailDraft:
    d = await db.get(EmailDraft, did)
    if not d or (p.role == "student" and d.created_by != p.id) or (p.role != "student" and d.org_id != p.org_id):
        raise HTTPException(404, "Draft not found")
    return d


@router.get("/drafts/{did}")
async def get_draft(did: uuid.UUID, p: Principal = Depends(get_principal), db: AsyncSession = Depends(get_db)):
    return row(await _draft(db, p, did))


class DraftIn(BaseModel):
    to_addr: str | None = Field(default=None, max_length=1000)
    cc_addr: str | None = Field(default=None, max_length=1000)
    subject: str | None = Field(default=None, max_length=500)
    body: str | None = Field(default=None, max_length=50000)
    account_id: uuid.UUID | None = None


@router.post("/drafts")
async def new_draft(body: DraftIn, p: Principal = Depends(get_principal), db: AsyncSession = Depends(get_db)):
    if not (body.to_addr and body.subject and body.body):
        raise HTTPException(422, "to_addr, subject and body are required")
    if body.account_id:
        await _acct(db, p, body.account_id)
    d = EmailDraft(org_id=p.org_id, created_by=p.id, kind="follow_up", status="pending_approval", **body.model_dump())
    db.add(d)
    await db.flush()
    return row(d)


@router.patch("/drafts/{did}")
async def edit_draft(did: uuid.UUID, body: DraftIn, p: Principal = Depends(get_principal), db: AsyncSession = Depends(get_db)):
    d = await _draft(db, p, did)
    if d.status in ("sent", "sending"):
        raise HTTPException(400, "Already sent")
    if body.account_id:
        await _acct(db, p, body.account_id)
    for k, v in body.model_dump(exclude_unset=True).items():
        setattr(d, k, v)
    d.status, d.approved_by, d.approved_at = "pending_approval", None, None  # edits require re-approval
    return row(d)


@router.post("/drafts/{did}/approve")
async def approve_and_send(did: uuid.UUID, p: Principal = Depends(get_principal), db: AsyncSession = Depends(get_db)):
    d = await _draft(db, p, did)
    if d.status not in ("pending_approval", "failed", "not_configured", "draft"):
        raise HTTPException(400, f"Draft is {d.status}")
    if d.kind == "hr_outreach" and p.role not in ("agency_admin", "recruiter"):
        raise HTTPException(403, "Only agency users can approve HR outreach")
    d.status, d.approved_by, d.approved_at = "approved", p.id, datetime.now(UTC)
    await audit(db, "email.approved", actor_user_id=p.id, org_id=p.org_id, target_type="email_draft", target_id=did,
                students=d.student_ids)
    from app.services.outbox import send_draft

    res = await send_draft(db, d)
    return {**row(d), "result": res}


@router.post("/drafts/{did}/cancel")
async def cancel_draft(did: uuid.UUID, p: Principal = Depends(get_principal), db: AsyncSession = Depends(get_db)):
    d = await _draft(db, p, did)
    if d.status == "sent":
        raise HTTPException(400, "Already sent")
    d.status = "cancelled"
    return row(d)


@router.get("/templates")
async def templates(p: Principal = Depends(get_principal), db: AsyncSession = Depends(get_db)):
    ts = (await db.execute(select(EmailTemplate).where((EmailTemplate.org_id == p.org_id) | EmailTemplate.org_id.is_(None))
                           .order_by(EmailTemplate.key))).scalars().all()
    return rows(ts)


class TemplateIn(BaseModel):
    key: str = Field(pattern=r"^[a-z0-9_]{2,60}$")
    name: str
    subject: str
    body: str


@router.put("/templates")
async def upsert_template(body: TemplateIn, p: Principal = Depends(get_principal), db: AsyncSession = Depends(get_db)):
    if p.role == "student":
        raise HTTPException(403, "Not available")
    t = (await db.execute(select(EmailTemplate).where(EmailTemplate.org_id == p.org_id, EmailTemplate.key == body.key))).scalar_one_or_none()
    if t is None:
        t = EmailTemplate(org_id=p.org_id, key=body.key, name=body.name, subject=body.subject, body=body.body)
        db.add(t)
    else:
        t.name, t.subject, t.body = body.name, body.subject, body.body
    await db.flush()
    return row(t)
