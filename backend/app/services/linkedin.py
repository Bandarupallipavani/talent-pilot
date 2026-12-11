"""LinkedIn: identity via "Sign In with LinkedIn using OpenID Connect", and the student's own connections via LinkedIn's
official data export (Settings -> Data privacy -> Get a copy of your data -> Connections).

LinkedIn offers apps no API to read a member's connections or to send messages (those are restricted to approved
partners), and its terms forbid automating the website. So TalentPilot never scrapes LinkedIn or messages anyone on
it: the Referral agent drafts each message, and the student sends it from their own LinkedIn account.
"""
import csv
import io
import re
from dataclasses import dataclass
from datetime import date, datetime
from urllib.parse import urlencode, urlparse

import httpx

from app.core.config import settings

AUTH_URL = "https://www.linkedin.com/oauth/v2/authorization"
TOKEN_URL = "https://www.linkedin.com/oauth/v2/accessToken"
USERINFO_URL = "https://api.linkedin.com/v2/userinfo"
SCOPES = ["openid", "profile", "email"]
MAX_CONTACTS = 30_000


class LinkedInNotConfigured(RuntimeError):
    pass


def configured() -> bool:
    return bool(settings.linkedin_client_id and settings.linkedin_client_secret)


def auth_url(state: str) -> str:
    if not configured():
        raise LinkedInNotConfigured("LinkedIn sign-in is not configured (LINKEDIN_CLIENT_ID / LINKEDIN_CLIENT_SECRET).")
    return AUTH_URL + "?" + urlencode({"response_type": "code", "client_id": settings.linkedin_client_id,
                                       "redirect_uri": settings.linkedin_redirect_uri, "state": state, "scope": " ".join(SCOPES)})


async def exchange_code(code: str) -> dict:
    async with httpx.AsyncClient(timeout=30) as c:
        r = await c.post(TOKEN_URL, data={"grant_type": "authorization_code", "code": code, "client_id": settings.linkedin_client_id,
                                          "client_secret": settings.linkedin_client_secret, "redirect_uri": settings.linkedin_redirect_uri})
        r.raise_for_status()
        tok = r.json()
        info = await c.get(USERINFO_URL, headers={"Authorization": f"Bearer {tok['access_token']}"})
        info.raise_for_status()
    u = info.json()
    return {"sub": u["sub"], "name": u.get("name") or " ".join(x for x in (u.get("given_name"), u.get("family_name")) if x),
            "email": u.get("email") if u.get("email_verified", True) else None, "picture": u.get("picture"),
            "access_token": tok["access_token"], "expires_in": int(tok.get("expires_in", 3600)),
            "scopes": (tok.get("scope") or " ".join(SCOPES)).replace(",", " ").split()}


# ------------------------------------------------------------------ companies
_SUFFIX = re.compile(
    r"\b(private|pvt|limited|ltd|llp|llc|inc|incorporated|corp|corporation|co|company|gmbh|plc|sa|ag|bv|pte|pty|"
    r"technologies|technology|tech|solutions|software|services|labs|systems|group|global|india|international)\b")


def norm_company(name: str | None) -> str:
    s = re.sub(r"[^a-z0-9 ]+", " ", (name or "").lower().replace("&", " and "))
    core = re.sub(r"\s+", " ", _SUFFIX.sub(" ", s)).strip()
    return core or re.sub(r"\s+", " ", s).strip()


def same_company(a: str | None, b: str | None) -> bool:
    """True when two company names refer to the same employer after removing legal and generic suffixes
    ("Google India Pvt Ltd" ~ "Google"). Requires whole-word overlap so "Meta" never matches "Metaverse Labs"."""
    x, y = norm_company(a), norm_company(b)
    if not x or not y:
        return False
    if x == y:
        return True
    short, long_ = sorted((x.split(), y.split()), key=len)
    return len("".join(short)) >= 3 and long_[: len(short)] == short


# ------------------------------------------------------------------ connections export
@dataclass
class Contact:
    full_name: str
    company: str | None
    position: str | None
    profile_url: str | None
    email: str | None
    connected_on: date | None

    @property
    def dedupe_key(self) -> str:
        return (self.profile_url or f"{self.full_name}|{self.company or ''}").lower()[:400]


_HEADER_ALIASES = {
    "first name": "first", "last name": "last", "name": "name", "full name": "name", "url": "url", "profile url": "url",
    "linkedin url": "url", "email address": "email", "email": "email", "company": "company", "position": "position",
    "title": "position", "connected on": "connected_on",
}


def _clean(v: str | None, limit: int) -> str | None:
    v = re.sub(r"\s+", " ", (v or "")).strip()
    return v[:limit] or None


def _linkedin_url(v: str | None) -> str | None:
    v = (v or "").strip()
    if not v:
        return None
    u = urlparse(v if "://" in v else f"https://{v}")
    host = (u.hostname or "").lower()
    if u.scheme not in ("http", "https") or not (host == "linkedin.com" or host.endswith(".linkedin.com")):
        return None  # only real LinkedIn profile links are kept (they become clickable in the UI)
    return f"https://www.linkedin.com{u.path}"[:500]


def _date(v: str | None) -> date | None:
    for fmt in ("%d %b %Y", "%Y-%m-%d", "%d/%m/%Y", "%b %d, %Y"):
        try:
            return datetime.strptime((v or "").strip(), fmt).date()
        except ValueError:
            continue
    return None


def parse_connections_csv(raw: bytes) -> tuple[list[Contact], int]:
    """Parse LinkedIn's Connections.csv (which starts with a few "Notes:" lines before the header) or any CSV with
    name/company/position columns. Returns (contacts, skipped_rows)."""
    text = raw.decode("utf-8-sig", errors="replace")
    lines = text.splitlines()
    start = next((i for i, ln in enumerate(lines[:40]) if re.search(r"(first name|full name|^name)\s*,", ln.strip().lower())), None)
    if start is None:
        raise ValueError("This doesn't look like LinkedIn's Connections.csv: no 'First Name' / 'Name' header row found.")
    reader = csv.reader(io.StringIO("\n".join(lines[start:])))
    header = [_HEADER_ALIASES.get(h.strip().lower(), "") for h in next(reader)]
    if not ({"first", "name"} & set(header)):
        raise ValueError("The CSV needs a 'First Name' or 'Name' column.")
    out, skipped, seen = [], 0, set()
    for row in reader:
        if len(out) >= MAX_CONTACTS:
            skipped += 1
            continue
        rec = {k: v for k, v in zip(header, row, strict=False) if k}  # short rows are allowed
        name = _clean(rec.get("name") or " ".join(x for x in (rec.get("first"), rec.get("last")) if x), 200)
        if not name:
            skipped += 1
            continue
        email = _clean(rec.get("email"), 320)
        c = Contact(full_name=name, company=_clean(rec.get("company"), 200), position=_clean(rec.get("position"), 300),
                    profile_url=_linkedin_url(rec.get("url")), email=email if email and "@" in email else None,
                    connected_on=_date(rec.get("connected_on")))
        if c.dedupe_key in seen:
            skipped += 1
            continue
        seen.add(c.dedupe_key)
        out.append(c)
    return out, skipped
