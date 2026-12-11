"""TalentPilot browser extension API.

The extension runs in the student's own Chrome. After the student approves an application in TalentPilot, it opens the
employer's form, fills the answers the student approved and attaches the tailored resume. It never clicks Submit: the
student reviews the form, completes any CAPTCHA and submits it themselves. When the employer's own confirmation page
loads, the extension reports it and the application is marked as applied.

Auth: a student pairs the extension with a short-lived code from Settings. The extension then holds a long-lived token
(only its SHA-256 is stored) that is accepted by the endpoints in this router and nowhere else.
"""
import secrets
import uuid
from datetime import UTC, datetime, timedelta
from typing import Literal
from urllib.parse import urlparse

from fastapi import APIRouter, Depends, Header, HTTPException, Request, Response
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.agents import ats_apply
from app.agents.profile_io import get_profile, profile_to_dict
from app.core.db import get_db
from app.core.deps import auth_rate_limit, current_student
from app.core.redis import get_redis
from app.models import Application, ApplicationHistory, ExtensionToken, Resume, ResumeVersion, Student, User
from app.services import apply_forms, resume_render, storage
from app.services.events import audit, notify
from app.services.text import sha256

router = APIRouter(prefix="/extension", tags=["extension"])

TOKEN_DAYS = 90
CODE_TTL = 600
_CODE_ALPHABET = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789"


# ------------------------------------------------------------------ pairing (from the TalentPilot web app)
@router.post("/pairing-code")
async def pairing_code(st: Student = Depends(current_student)):
    code = "".join(secrets.choice(_CODE_ALPHABET) for _ in range(8))
    await get_redis().set(f"extpair:{code}", str(st.user_id), ex=CODE_TTL)
    return {"code": f"{code[:4]}-{code[4:]}", "expires_in": CODE_TTL}


@router.get("/connections")
async def connections(st: Student = Depends(current_student), db: AsyncSession = Depends(get_db)):
    rows = (await db.execute(select(ExtensionToken).where(ExtensionToken.user_id == st.user_id, ExtensionToken.revoked_at.is_(None))
                             .order_by(ExtensionToken.created_at.desc()))).scalars().all()
    now = datetime.now(UTC)
    return [{"id": str(t.id), "label": t.label, "created_at": t.created_at, "last_used_at": t.last_used_at,
             "expires_at": t.expires_at, "expired": t.expires_at < now} for t in rows]


@router.delete("/connections/{cid}")
async def revoke(cid: uuid.UUID, st: Student = Depends(current_student), db: AsyncSession = Depends(get_db)):
    t = await db.get(ExtensionToken, cid)
    if not t or t.user_id != st.user_id:
        raise HTTPException(404, "Connection not found")
    t.revoked_at = datetime.now(UTC)
    await audit(db, "extension.revoked", actor_user_id=st.user_id, org_id=st.org_id, target_type="extension_token", target_id=cid)
    return {"ok": True}


class PairIn(BaseModel):
    code: str = Field(min_length=8, max_length=12)
    label: str = Field(default="Chrome extension", max_length=120)


@router.post("/pair", dependencies=[Depends(auth_rate_limit)])
async def pair(body: PairIn, db: AsyncSession = Depends(get_db)):
    code = body.code.upper().replace("-", "").replace(" ", "")
    uid = await get_redis().getdel(f"extpair:{code}")
    if not uid:
        raise HTTPException(400, "That code is invalid or has expired. Create a new one in TalentPilot → Settings → Browser extension.")
    user = await db.get(User, uuid.UUID(uid if isinstance(uid, str) else uid.decode()))
    if not user or not user.is_active or user.role != "student":
        raise HTTPException(400, "That code is invalid or has expired.")
    token = "tpx_" + secrets.token_urlsafe(32)
    t = ExtensionToken(user_id=user.id, token_hash=sha256(token), label=body.label, expires_at=datetime.now(UTC) + timedelta(days=TOKEN_DAYS))
    db.add(t)
    await db.flush()
    await audit(db, "extension.paired", actor_user_id=user.id, org_id=user.org_id, target_type="extension_token", target_id=t.id)
    return {"token": token, "expires_at": t.expires_at, "user": {"full_name": user.full_name, "email": user.email}}


# ------------------------------------------------------------------ extension-authenticated endpoints
async def ext_student(authorization: str = Header(default=""), db: AsyncSession = Depends(get_db)) -> tuple[User, Student]:
    if not authorization.startswith("Extension "):
        raise HTTPException(401, "Extension token required")
    t = (await db.execute(select(ExtensionToken).where(ExtensionToken.token_hash == sha256(authorization[10:].strip())))).scalar_one_or_none()
    now = datetime.now(UTC)
    if not t or t.revoked_at or t.expires_at < now:
        raise HTTPException(401, "This extension is no longer connected. Pair it again from TalentPilot → Settings.")
    user = await db.get(User, t.user_id)
    st = (await db.execute(select(Student).where(Student.user_id == t.user_id))).scalar_one_or_none()
    if not user or not user.is_active or not st:
        raise HTTPException(401, "Account unavailable")
    if not t.last_used_at or now - t.last_used_at > timedelta(minutes=5):
        t.last_used_at = now
    return user, st


Ext = Depends(ext_student)


@router.get("/me")
async def me(who: tuple = Ext):
    user, _ = who
    return {"full_name": user.full_name, "email": user.email}


def _ready(a: Application) -> bool:
    return a.approval_status == "approved" and a.submitted_at is None and a.status not in ("withdrawn",)


@router.get("/applications")
async def ready_applications(who: tuple = Ext, db: AsyncSession = Depends(get_db)):
    """Applications the student approved and hasn't submitted yet — the only ones the extension may fill."""
    _, st = who
    apps = (await db.execute(select(Application).where(Application.student_id == st.id, Application.approval_status == "approved",
                                                       Application.submitted_at.is_(None)).order_by(Application.approved_at.desc()))).scalars().all()
    return [{"id": str(a.id), "title": a.job.title, "company": a.job.company_name, "apply_url": a.job.apply_url or a.job.url,
             "ats": (a.form_schema or {}).get("ats"), "approved_at": a.approved_at} for a in apps if _ready(a)]


async def _app_for(db, st: Student, aid: uuid.UUID) -> Application:
    a = await db.get(Application, aid)
    if not a or a.student_id != st.id:
        raise HTTPException(404, "Application not found")
    if a.approval_status != "approved":
        raise HTTPException(403, "Approve this application in TalentPilot before the extension can fill it.")
    if a.submitted_at is not None:
        raise HTTPException(409, "This application is already marked as submitted.")
    return a


@router.get("/applications/{aid}/package")
async def package(aid: uuid.UUID, who: tuple = Ext, db: AsyncSession = Depends(get_db)):
    user, st = who
    a = await _app_for(db, st, aid)
    pd = profile_to_dict(await get_profile(db, st.id))
    first, _, last = (pd.get("full_name") or user.full_name or "").partition(" ")
    links = {k.lower(): v for k, v in (pd.get("links") or {}).items() if v}
    files = [{"kind": "resume", "url": f"/api/extension/applications/{a.id}/files/resume", "filename": _filename(pd, user, "Resume")}]
    if a.cover_letter:
        files.append({"kind": "cover_letter", "url": f"/api/extension/applications/{a.id}/files/cover_letter",
                      "filename": _filename(pd, user, "Cover_Letter")})
    await audit(db, "extension.package_fetched", actor_user_id=user.id, org_id=st.org_id, target_type="application", target_id=a.id)
    return {
        "application_id": str(a.id),
        "job": {"title": a.job.title, "company": a.job.company_name, "apply_url": a.job.apply_url or a.job.url},
        "ats": (a.form_schema or {}).get("ats"),
        "fields": [{k: x.get(k) for k in ("key", "question", "type", "required", "options", "answer", "source")}
                   for x in (a.answers or [])],
        "profile": {"first_name": first, "last_name": last, "full_name": pd.get("full_name") or user.full_name,
                    "email": pd.get("email") or user.email, "phone": st.phone or pd.get("phone"),
                    "location": st.location or pd.get("location"),
                    "linkedin": st.linkedin_url or links.get("linkedin"), "github": st.github_url or links.get("github"),
                    "portfolio": st.portfolio_url or links.get("portfolio") or links.get("website")},
        "cover_letter": a.cover_letter or "",
        "files": files,
    }


def _filename(pd: dict, user: User, what: str) -> str:
    name = "".join(ch if ch.isalnum() else "_" for ch in (pd.get("full_name") or user.full_name or "Candidate")).strip("_")[:60]
    return f"{name}_{what}.pdf"


@router.get("/applications/{aid}/files/{kind}")
async def file(aid: uuid.UUID, kind: Literal["resume", "cover_letter"], who: tuple = Ext, db: AsyncSession = Depends(get_db)):
    user, st = who
    a = await _app_for(db, st, aid)
    pd = profile_to_dict(await get_profile(db, st.id))
    if kind == "cover_letter":
        if not a.cover_letter:
            raise HTTPException(404, "No cover letter")
        data = resume_render.render_letter_pdf(a.cover_letter, title=f"Cover letter — {a.job.title}", author=pd.get("full_name") or user.full_name)
        return Response(data, media_type="application/pdf")
    v = await db.get(ResumeVersion, a.resume_version_id) if a.resume_version_id else None
    if v and v.pdf_key:
        return Response(storage.get(v.pdf_key), media_type="application/pdf")
    r = (await db.execute(select(Resume).where(Resume.student_id == st.id, Resume.is_primary.is_(True)))).scalar_one_or_none()
    if not r:
        raise HTTPException(404, "No resume available")
    return Response(storage.get(r.storage_key), media_type=r.mime_type)


class EventIn(BaseModel):
    type: Literal["filled", "submitted"]
    url: str = Field(max_length=2000)
    filled: int | None = Field(default=None, ge=0, le=500)
    needs_attention: list[str] = Field(default_factory=list, max_length=100)
    captcha: bool | None = None


def _same_form_site(url: str, apply_url: str | None) -> bool:
    host = (urlparse(url).hostname or "").lower()
    want = (urlparse(apply_url or "").hostname or "").lower()
    if not host or urlparse(url).scheme not in ("https", "http"):
        return False
    if host == want:
        return True
    for family in (apply_forms.GREENHOUSE_HOSTS, apply_forms.LEVER_HOSTS):
        if host in family and (want in family or want.endswith(".greenhouse.io") or want.endswith(".lever.co")):
            return True
    return False


@router.post("/applications/{aid}/events")
async def event(aid: uuid.UUID, body: EventIn, request: Request, who: tuple = Ext, db: AsyncSession = Depends(get_db)):
    user, st = who
    a = await _app_for(db, st, aid)
    apply_url = a.job.apply_url or a.job.url
    now = datetime.now(UTC)
    if body.type == "filled":
        todo = [q[:120] for q in body.needs_attention[:20]]
        note = f"Extension filled {body.filled or 0} field(s) on the employer's form" + (
            f"; still needs you: {', '.join(todo)}" if todo else "") + ("; the form has a CAPTCHA for you to complete" if body.captcha else "")
        db.add(ApplicationHistory(application_id=a.id, from_status=a.status, to_status=a.status, actor_agent="application",
                                  note=note[:2000], at=now))
        await audit(db, "extension.form_filled", actor_user_id=user.id, org_id=st.org_id, target_type="application", target_id=a.id,
                    filled=body.filled, needs_attention=len(todo))
        return {"ok": True}
    # "submitted": the employer's own confirmation page loaded after the student clicked Submit.
    if not _same_form_site(body.url, apply_url):
        raise HTTPException(400, "That page isn't on the employer's application site for this job.")
    a.submitted_at = now
    a.submission_method = "extension_assisted"
    a.confirmation_ref = f"Employer confirmation page: {body.url}"[:300]
    await ats_apply.set_status(db, a, "applied", user_id=user.id,
                               note="You submitted it on the employer's form; the TalentPilot extension saw the employer's confirmation page.")
    await notify(db, user.id, "application", f"Application submitted: {a.job.title}",
                 f"{a.job.company_name} showed its confirmation page. TalentPilot will watch for their reply.",
                 data={"application_id": str(a.id), "link": f"/student/applications/{a.id}"}, dedupe_key=f"submitted:{a.id}")
    await audit(db, "application.submitted", actor_user_id=user.id, org_id=st.org_id, target_type="application", target_id=a.id,
                via="extension", ip=request.client.host if request.client else None)
    return {"ok": True, "status": a.status}
