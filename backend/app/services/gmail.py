"""Gmail API via Google OAuth 2.0 (authorization-code flow, offline access). Tokens are encrypted at rest.
Requires GOOGLE_CLIENT_ID / GOOGLE_CLIENT_SECRET / GOOGLE_REDIRECT_URI and the Gmail API enabled in the
Google Cloud project. The gmail.readonly and gmail.send scopes are 'restricted' scopes: production use by
external users requires Google's OAuth verification + security assessment."""
import base64
import re
from datetime import UTC, datetime, timedelta
from email.message import EmailMessage
from email.utils import parseaddr, parsedate_to_datetime
from urllib.parse import urlencode

import httpx

from app.core.config import settings
from app.core.security import decrypt, encrypt
from app.services.text import html_to_text

AUTH_URL = "https://accounts.google.com/o/oauth2/v2/auth"
TOKEN_URL = "https://oauth2.googleapis.com/token"
API = "https://gmail.googleapis.com/gmail/v1/users/me"
SCOPES_READ = ["https://www.googleapis.com/auth/gmail.readonly", "openid", "email"]
SCOPE_SEND = "https://www.googleapis.com/auth/gmail.send"


class GmailNotConfigured(RuntimeError):
    pass


def configured() -> bool:
    return bool(settings.google_client_id and settings.google_client_secret)


def auth_url(state: str, allow_send: bool) -> str:
    if not configured():
        raise GmailNotConfigured("Google OAuth is not configured (GOOGLE_CLIENT_ID / GOOGLE_CLIENT_SECRET).")
    scopes = SCOPES_READ + ([SCOPE_SEND] if allow_send else [])
    return AUTH_URL + "?" + urlencode({
        "client_id": settings.google_client_id, "redirect_uri": settings.google_redirect_uri, "response_type": "code",
        "scope": " ".join(scopes), "access_type": "offline", "prompt": "consent", "state": state,
        "include_granted_scopes": "true",
    })


async def exchange_code(code: str) -> dict:
    async with httpx.AsyncClient(timeout=30) as c:
        r = await c.post(TOKEN_URL, data={"code": code, "client_id": settings.google_client_id,
                                          "client_secret": settings.google_client_secret,
                                          "redirect_uri": settings.google_redirect_uri, "grant_type": "authorization_code"})
        r.raise_for_status()
        tok = r.json()
        info = await c.get(f"{API}/profile", headers={"Authorization": f"Bearer {tok['access_token']}"})
        info.raise_for_status()
    return {"email": info.json()["emailAddress"], "access_token": tok["access_token"],
            "refresh_token": tok.get("refresh_token"), "expires_in": tok.get("expires_in", 3600),
            "scopes": tok.get("scope", "").split()}


async def access_token(account) -> str:
    """Return a valid access token, refreshing if needed (mutates account; caller commits)."""
    if account.access_token_enc and account.token_expires_at and account.token_expires_at > datetime.now(UTC) + timedelta(minutes=2):
        return decrypt(account.access_token_enc)
    if not account.refresh_token_enc:
        raise GmailNotConfigured("No refresh token; reconnect Gmail")
    async with httpx.AsyncClient(timeout=30) as c:
        r = await c.post(TOKEN_URL, data={"client_id": settings.google_client_id, "client_secret": settings.google_client_secret,
                                          "refresh_token": decrypt(account.refresh_token_enc), "grant_type": "refresh_token"})
    if r.status_code in (400, 401):
        account.status = "revoked"
        raise GmailNotConfigured("Gmail access was revoked; reconnect Gmail")
    r.raise_for_status()
    tok = r.json()
    account.access_token_enc = encrypt(tok["access_token"])
    account.token_expires_at = datetime.now(UTC) + timedelta(seconds=tok.get("expires_in", 3600))
    return tok["access_token"]


def _body(payload: dict) -> str:
    plain, html = [], []

    def walk(p):
        mime = p.get("mimeType", "")
        data = p.get("body", {}).get("data")
        if data and mime == "text/plain":
            plain.append(base64.urlsafe_b64decode(data + "==").decode("utf-8", "replace"))
        elif data and mime == "text/html":
            html.append(base64.urlsafe_b64decode(data + "==").decode("utf-8", "replace"))
        for part in p.get("parts", []) or []:
            walk(part)

    walk(payload)
    return "\n".join(plain) if plain else html_to_text("\n".join(html))


async def list_recent(account, days: int = 14, max_results: int = 100) -> list[dict]:
    tok = await access_token(account)
    out = []
    async with httpx.AsyncClient(timeout=30, headers={"Authorization": f"Bearer {tok}"}) as c:
        r = await c.get(f"{API}/messages", params={"q": f"newer_than:{days}d -category:promotions -category:social",
                                                    "maxResults": max_results})
        r.raise_for_status()
        for m in r.json().get("messages", []):
            d = await c.get(f"{API}/messages/{m['id']}", params={"format": "full"})
            if d.status_code != 200:
                continue
            msg = d.json()
            headers = {h["name"].lower(): h["value"] for h in msg.get("payload", {}).get("headers", [])}
            try:
                received = parsedate_to_datetime(headers.get("date")) if headers.get("date") else None
            except (TypeError, ValueError):
                received = None
            out.append({
                "id": msg["id"], "thread_id": msg.get("threadId"), "from": headers.get("from", ""),
                "to": headers.get("to"), "subject": headers.get("subject", ""), "snippet": msg.get("snippet"),
                "body": _body(msg.get("payload", {}))[:50000],
                "received_at": received or datetime.fromtimestamp(int(msg.get("internalDate", "0")) / 1000, tz=UTC),
            })
    return out


async def send(account, to: str, subject: str, body: str, cc: str | None = None,
               attachments: list[tuple[str, bytes, str]] | None = None) -> str:
    if SCOPE_SEND not in (account.scopes or []):
        raise GmailNotConfigured("This Gmail connection does not include send permission")
    tok = await access_token(account)
    msg = EmailMessage()
    msg["To"], msg["From"], msg["Subject"] = to, account.email, subject
    if cc:
        msg["Cc"] = cc
    msg.set_content(body)
    for filename, data, mime in attachments or []:
        mt, _, st = mime.partition("/")
        msg.add_attachment(data, maintype=mt, subtype=st, filename=filename)
    raw = base64.urlsafe_b64encode(msg.as_bytes()).decode()
    async with httpx.AsyncClient(timeout=30) as c:
        r = await c.post(f"{API}/messages/send", headers={"Authorization": f"Bearer {tok}"}, json={"raw": raw})
        r.raise_for_status()
    return r.json()["id"]


def sender_email(from_header: str) -> str:
    return parseaddr(from_header)[1].lower()


def domain_of(email: str) -> str:
    return re.sub(r"^.*@", "", email or "").lower()
