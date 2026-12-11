"""Approved outbound email dispatch with consent re-verification at send time."""
from datetime import UTC, datetime

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import EmailAccount, EmailDraft, HiringRequirement, HRContact, ReferralRequest, User
from app.services import gmail, mailer
from app.services.events import audit


async def send_draft(db: AsyncSession, d: EmailDraft) -> dict:
    if d.status not in ("approved", "failed"):
        return {"status": d.status, "note": "draft is not approved"}
    # Re-check consent at send time: a student may have revoked it after approval.
    if d.student_ids and d.requirement_id:
        from app.agents.recruiting import consent_granted

        req = await db.get(HiringRequirement, d.requirement_id)
        for sid in d.student_ids:
            if not await consent_granted(db, sid, d.org_id, req.id, req.company_id):
                d.status, d.error = "cancelled", f"Consent for student {sid} is no longer active; email not sent."
                await audit(db, "email.blocked_no_consent", org_id=d.org_id, target_type="email_draft", target_id=d.id)
                return {"status": "cancelled"}
    if d.hr_contact_id:
        contact = await db.get(HRContact, d.hr_contact_id)
        if contact and contact.status == "do_not_contact":
            d.status, d.error = "cancelled", f"{contact.name} is marked do-not-contact; email not sent."
            await audit(db, "email.blocked_do_not_contact", org_id=d.org_id, target_type="email_draft", target_id=d.id)
            return {"status": "cancelled", "error": d.error}
    d.status = "sending"
    acct = await db.get(EmailAccount, d.account_id) if d.account_id else None
    if acct and gmail.SCOPE_SEND in (acct.scopes or []) and acct.status == "connected":
        try:
            mid = await gmail.send(acct, d.to_addr, d.subject, d.body, d.cc_addr)
            d.status, d.send_via, d.provider_message_id, d.sent_at = "sent", "gmail", mid, datetime.now(UTC)
        except Exception as e:
            d.status, d.error = "failed", str(e)[:500]
    else:
        # A student's referral request goes out from the platform address, so replies must reach the student.
        reply_to = None
        if d.kind == "referral_request" and d.created_by:
            u = await db.get(User, d.created_by)
            reply_to = u.email if u else None
        res = await mailer.send([a.strip() for a in d.to_addr.split(",")], d.subject, d.body,
                                cc=[a.strip() for a in d.cc_addr.split(",")] if d.cc_addr else None, reply_to=reply_to)
        d.status, d.error, d.send_via = res.status, res.error, "smtp"
        if res.status == "sent":
            d.provider_message_id, d.sent_at = res.message_id, datetime.now(UTC)
    if d.status == "sent" and d.hr_contact_id:
        c = await db.get(HRContact, d.hr_contact_id)
        if c:
            c.last_contacted_at = d.sent_at
    if d.kind == "referral_request":
        ref = (await db.execute(select(ReferralRequest).where(ReferralRequest.email_draft_id == d.id))).scalar_one_or_none()
        if ref is not None and d.status == "sent":
            ref.status, ref.sent_at = "sent", d.sent_at
            ref.history = [*(ref.history or []), {"at": d.sent_at.isoformat(), "event": "sent", "via": d.send_via}]
    await audit(db, f"email.{d.status}", actor_user_id=d.approved_by, org_id=d.org_id, target_type="email_draft",
                target_id=d.id, to=d.to_addr, via=d.send_via)
    return {"status": d.status, "error": d.error}
