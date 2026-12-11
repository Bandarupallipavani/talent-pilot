"""Outbound email via SMTP (any provider: SES, SendGrid, Postmark, Mailgun, Gmail SMTP relay...).
If SMTP is not configured, send() returns status 'not_configured' — callers must surface this honestly."""
import asyncio
import smtplib
import ssl
from dataclasses import dataclass
from email.message import EmailMessage
from email.utils import make_msgid

from app.core.config import settings


@dataclass
class SendResult:
    status: str  # sent | not_configured | failed
    message_id: str | None = None
    error: str | None = None


def configured() -> bool:
    return bool(settings.smtp_host)


def _send_sync(to: list[str], subject: str, body: str, cc: list[str] | None,
               attachments: list[tuple[str, bytes, str]] | None, reply_to: str | None) -> SendResult:
    msg = EmailMessage()
    msg["From"] = settings.smtp_from
    msg["To"] = ", ".join(to)
    if cc:
        msg["Cc"] = ", ".join(cc)
    if reply_to:
        msg["Reply-To"] = reply_to
    msg["Subject"] = subject
    mid = make_msgid(domain="talentpilot")
    msg["Message-ID"] = mid
    msg.set_content(body)
    for filename, data, mime in attachments or []:
        maintype, _, subtype = mime.partition("/")
        msg.add_attachment(data, maintype=maintype, subtype=subtype, filename=filename)
    try:
        with smtplib.SMTP(settings.smtp_host, settings.smtp_port, timeout=30) as s:
            if settings.smtp_starttls:
                s.starttls(context=ssl.create_default_context())
            if settings.smtp_user:
                s.login(settings.smtp_user, settings.smtp_password)
            s.send_message(msg)
        return SendResult("sent", mid)
    except Exception as e:
        return SendResult("failed", error=str(e)[:500])


async def send(to: list[str], subject: str, body: str, *, cc: list[str] | None = None,
               attachments: list[tuple[str, bytes, str]] | None = None, reply_to: str | None = None) -> SendResult:
    if not configured():
        return SendResult("not_configured", error="SMTP_HOST is not configured; email was not sent.")
    return await asyncio.to_thread(_send_sync, to, subject, body, cc, attachments, reply_to)
