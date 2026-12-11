"""Agent 10 — Email Intelligence."""
from datetime import UTC, datetime

from sqlalchemy import select
from sqlalchemy.dialects.postgresql import insert as pg_insert

from app.agents.base import AgentSpec, RunContext, action, llm_allowed, register
from app.models import Application, EmailAccount, EmailMessage, HRContact, Job, Student, User
from app.services import email_classifier as ec
from app.services import gmail, llm
from app.services.events import notify, usage

SPEC = register(AgentSpec(
    key="email_intelligence", name="Email Intelligence Agent",
    description="Reads authorized Gmail inboxes (OAuth), identifies recruitment emails, classifies them into 8 "
                "categories, extracts requirements/interview details, summarizes and drafts replies. Never sends "
                "without explicit approval.",
    tools=["gmail_api_readonly", "classifier", "extractor", "summarizer", "reply_drafter", "prompt_injection_guard", "llm_classification"],
    permissions=["email:own:read", "drafts:write"],
    human_approval=["send_email"],
))

CLASSIFY_SCHEMA = {"type": "object", "properties": {
    "category": {"type": "string", "enum": ec.CATEGORIES},
    "summary": {"type": "string"},
    "role": {"type": ["string", "null"]},
    "company": {"type": ["string", "null"]},
}}


async def process_message(ctx: RunContext, acct: EmailAccount, raw: dict) -> EmailMessage | None:
    db = ctx.db
    flags = ec.detect_injection(f"{raw['subject']}\n{raw['body']}")
    cls = ec.classify(raw["subject"], raw["body"], raw["from"])
    extracted = ec.extract(raw["subject"], raw["body"], cls["category"])
    summary = ec.summarize(raw["subject"], raw["body"], cls["category"], extracted)
    if cls["is_recruitment"] and await llm_allowed(db, SPEC.key):
        try:
            res = await llm.structured(
                "Classify recruitment emails and summarize them in one or two neutral sentences.",
                llm.wrap_untrusted("email", f"From: {raw['from']}\nSubject: {raw['subject']}\n\n{raw['body']}", 12000),
                CLASSIFY_SCHEMA, effort="low", max_tokens=2000)
            ctx.used_llm(res)
            cls["category"] = res.data["category"]
            summary = f"[{ec.CATEGORY_LABELS[cls['category']]}] {res.data['summary']}"
            for k in ("role", "company"):
                if res.data.get(k) and not extracted.get(k):
                    extracted[k] = res.data[k]
            await usage(db, "llm", org_id=acct.org_id, user_id=acct.user_id, agent=SPEC.key,
                        input_tokens=res.input_tokens, output_tokens=res.output_tokens)
        except llm.LLMUnavailable:
            pass
    sender = gmail.sender_email(raw["from"])
    contact = (await db.execute(select(HRContact).where(HRContact.org_id == acct.org_id, HRContact.email == sender))).scalar_one_or_none()
    vals = dict(account_id=acct.id, org_id=acct.org_id, provider_message_id=raw["id"], thread_id=raw.get("thread_id"),
                from_addr=raw["from"][:400], to_addr=raw.get("to"), subject=raw["subject"][:1000], snippet=raw.get("snippet"),
                body_text=raw["body"], received_at=raw["received_at"], is_recruitment=cls["is_recruitment"],
                category=cls["category"], confidence=cls["confidence"], summary=summary, extracted=extracted,
                injection_flags=flags, hr_contact_id=contact.id if contact else None,
                created_at=datetime.now(UTC), updated_at=datetime.now(UTC))
    stmt = pg_insert(EmailMessage).values(**vals).on_conflict_do_nothing(index_elements=["account_id", "provider_message_id"]).returning(EmailMessage.id)
    new_id = (await db.execute(stmt)).scalar_one_or_none()
    if new_id is None:
        return None
    msg = await db.get(EmailMessage, new_id)
    if contact:
        contact.last_contacted_at = raw["received_at"]
    await _link_to_application(ctx, acct, msg)
    return msg


async def _link_to_application(ctx: RunContext, acct: EmailAccount, msg: EmailMessage) -> None:
    """For students: attach recruiter emails to the matching application and advance its stage."""
    db = ctx.db
    user = await db.get(User, acct.user_id)
    if user.role != "student" or not msg.is_recruitment:
        return
    student = (await db.execute(select(Student).where(Student.user_id == user.id))).scalar_one()
    apps = (await db.execute(select(Application).join(Job).where(Application.student_id == student.id,
                                                                  Application.status.in_(["applied", "under_review", "shortlisted", "interview_scheduled"])))).scalars().all()
    text = f"{msg.subject} {msg.body_text or ''}".lower()
    dom = gmail.domain_of(gmail.sender_email(msg.from_addr))
    for app in apps:
        company = app.job.company_name.lower()
        if company and (company in text or company.split()[0] in dom):
            msg.application_id = app.id
            from app.agents.ats_apply import set_status

            stage = {"rejection": "rejected", "shortlisted": "shortlisted", "interview_invitation": "interview_scheduled"}.get(msg.category)
            if stage:
                await set_status(db, app, stage, agent=SPEC.key, note=f"Detected from email: {msg.subject[:120]}")
            await notify(db, user.id, "hr", f"Recruiter update: {app.job.company_name}", msg.summary or msg.subject,
                         data={"email_id": str(msg.id), "application_id": str(app.id), "link": "/inbox"},
                         priority="high" if stage else "normal", dedupe_key=f"email:{msg.id}")
            break


@action("email_intelligence", "sync_account")
async def sync_account(ctx: RunContext, account_id, days: int = 14) -> dict:
    db = ctx.db
    acct = await db.get(EmailAccount, account_id)
    if acct is None or acct.status != "connected":
        return {"status": "not_connected"}
    raws = await gmail.list_recent(acct, days=days)
    new = rec = 0
    for raw in raws:
        msg = await process_message(ctx, acct, raw)
        if msg:
            new += 1
            rec += int(msg.is_recruitment)
    acct.last_sync_at = datetime.now(UTC)
    await usage(db, "email", org_id=acct.org_id, user_id=acct.user_id, agent=SPEC.key, units=len(raws))
    return {"fetched": len(raws), "new": new, "recruitment": rec}
