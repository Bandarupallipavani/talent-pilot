import re
import uuid
from datetime import UTC, datetime, timedelta
from typing import Literal

import jwt
from fastapi import APIRouter, Depends, HTTPException, Request, Response
from pydantic import BaseModel, EmailStr, Field, field_validator
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.common import row, rows
from app.core.config import settings
from app.core.db import get_db
from app.core.deps import Principal, auth_rate_limit, client_ip, get_principal
from app.core.permissions import ROLES
from app.core.security import (
    create_access_token,
    create_refresh_token,
    decode_token,
    hash_password,
    random_token,
    verify_password,
)
from app.models import (
    AgencyMember,
    Application,
    CandidateProfile,
    Company,
    EmailAccount,
    Employer,
    JobMonitor,
    Notification,
    Organization,
    RefreshSession,
    Resume,
    ResumeVersion,
    Student,
    StudentConsent,
    Subscription,
    SubscriptionPlan,
    User,
)
from app.services import storage
from app.services.text import sha256
from app.services.events import audit

router = APIRouter(prefix="/auth", tags=["auth"])


def _strong(pw: str) -> str:
    if len(pw) < 10 or not re.search(r"[A-Za-z]", pw) or not re.search(r"\d", pw):
        raise ValueError("Password must be at least 10 characters and include letters and numbers")
    return pw


class RegisterIn(BaseModel):
    email: EmailStr
    password: str
    full_name: str = Field(min_length=2, max_length=200)
    account_type: Literal["student", "agency", "employer"] = "student"
    organization_name: str | None = Field(default=None, max_length=200)
    website: str | None = None

    _pw = field_validator("password")(lambda cls, v: _strong(v))


class LoginIn(BaseModel):
    # Plain string: login only looks up an existing account, and deployment-internal admin addresses (e.g. *.local)
    # are valid identifiers even though EmailStr rejects reserved domains. Registration still validates strictly.
    email: str = Field(min_length=3, max_length=320)
    password: str = Field(max_length=256)


def _slug(name: str) -> str:
    return (re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-")[:80] or "org") + "-" + uuid.uuid4().hex[:6]


async def _free_plan(db: AsyncSession, audience: str):
    return (await db.execute(select(SubscriptionPlan).where(SubscriptionPlan.audience == audience,
                                                            SubscriptionPlan.price_minor == 0).order_by(SubscriptionPlan.sort_order).limit(1))).scalar_one_or_none()


async def _start_subscription(db: AsyncSession, org_id, audience: str):
    plan = await _free_plan(db, audience)
    if plan:
        now = datetime.now(UTC)
        db.add(Subscription(org_id=org_id, plan_id=plan.id, status="active", current_period_start=now,
                            current_period_end=now + timedelta(days=30), credits_remaining=plan.ai_credits))


REFRESH_COOKIE = "tp_refresh"


def _set_refresh_cookie(response: Response, token: str) -> None:
    # httpOnly + SameSite=Strict + scoped to the auth endpoints: the web app never needs to read the refresh token,
    # so it is kept out of JavaScript entirely (the access token lives only in memory).
    response.set_cookie(REFRESH_COOKIE, token, max_age=settings.refresh_token_days * 86400, httponly=True,
                        secure=settings.is_production, samesite="strict", path="/api/auth")


async def _issue(db: AsyncSession, user: User, request: Request, response: Response | None = None) -> dict:
    refresh = create_refresh_token(str(user.id), user.token_version)
    if response is not None:
        _set_refresh_cookie(response, refresh)
    payload = decode_token(refresh, "refresh")
    db.add(RefreshSession(user_id=user.id, jti=payload["jti"], expires_at=datetime.fromtimestamp(payload["exp"], UTC),
                          user_agent=(request.headers.get("user-agent") or "")[:300], meta={"ip": client_ip(request)}))
    return {"access_token": create_access_token(str(user.id), user.role, str(user.org_id)), "refresh_token": refresh,
            "token_type": "bearer", "user": user_out(user)}


def user_out(u: User) -> dict:
    return {"id": str(u.id), "email": u.email, "full_name": u.full_name, "role": u.role, "org_id": str(u.org_id),
            "org_name": u.org.name if u.org else None, "org_kind": u.org.kind if u.org else None,
            "email_verified": u.email_verified, "notification_prefs": u.notification_prefs or {},
            "permissions": ROLES.get(u.role, ("", []))[1]}


@router.post("/register", dependencies=[Depends(auth_rate_limit)])
async def register(body: RegisterIn, request: Request, response: Response, db: AsyncSession = Depends(get_db)):
    email = body.email.lower()
    if (await db.execute(select(User).where(User.email == email))).scalar_one_or_none():
        raise HTTPException(409, "An account with this email already exists")
    if body.account_type == "student":
        org = Organization(name=f"{body.full_name} (personal)", kind="personal", slug=_slug(body.full_name))
        role = "student"
    else:
        if not body.organization_name:
            raise HTTPException(422, "organization_name is required for agency and employer accounts")
        org = Organization(name=body.organization_name, kind=body.account_type, slug=_slug(body.organization_name),
                           website=body.website)
        role = "agency_admin" if body.account_type == "agency" else "employer"
    db.add(org)
    await db.flush()
    user = User(email=email, password_hash=hash_password(body.password), full_name=body.full_name, role=role, org_id=org.id,
                notification_prefs={"email": {"new_job": False, "approval": True, "interview": True, "hr": True},
                                    "browser_push": True, "daily_digest": False})
    db.add(user)
    await db.flush()
    if role == "student":
        st = Student(user_id=user.id, org_id=org.id, preferences={"work_modes": [], "locations": [], "employment_types": [],
                                                                   "titles": [], "posted_within_days": 30})
        db.add(st)
        await db.flush()
        db.add(JobMonitor(student_id=st.id, frequency_minutes=60, next_run_at=datetime.now(UTC) + timedelta(minutes=5)))
        await _start_subscription(db, org.id, "student")
    elif role == "agency_admin":
        db.add(AgencyMember(org_id=org.id, user_id=user.id, member_role="owner"))
        await _start_subscription(db, org.id, "agency")
    else:
        company = Company(name=body.organization_name, normalized_name=re.sub(r"[^a-z0-9]+", " ", body.organization_name.lower()).strip(),
                          owner_org_id=org.id, verification="unverified", careers_url=body.website)
        db.add(company)
        await db.flush()
        db.add(Employer(org_id=org.id, company_id=company.id))
        await _start_subscription(db, org.id, "employer")
    await db.refresh(user, ["org"])
    await audit(db, "auth.register", actor_user_id=user.id, org_id=org.id, ip=client_ip(request), role=role)
    return await _issue(db, user, request, response)


@router.post("/login", dependencies=[Depends(auth_rate_limit)])
async def login(body: LoginIn, request: Request, response: Response, db: AsyncSession = Depends(get_db)):
    user = (await db.execute(select(User).where(User.email == body.email.lower()))).scalar_one_or_none()
    now = datetime.now(UTC)
    if user and user.locked_until and user.locked_until > now:
        raise HTTPException(423, "Account temporarily locked after repeated failed logins. Try again later.")
    if not user or not user.password_hash or not verify_password(body.password, user.password_hash) or not user.is_active or user.deleted_at:
        if user:
            user.failed_logins += 1
            if user.failed_logins >= 5:
                user.locked_until = now + timedelta(minutes=15)
                user.failed_logins = 0
            await audit(db, "auth.login_failed", actor_user_id=user.id, org_id=user.org_id, ip=client_ip(request))
            await db.commit()
        raise HTTPException(401, "Invalid email or password")
    user.failed_logins, user.locked_until, user.last_login_at = 0, None, now
    await audit(db, "auth.login", actor_user_id=user.id, org_id=user.org_id, ip=client_ip(request))
    return await _issue(db, user, request, response)


class RefreshIn(BaseModel):
    refresh_token: str | None = None


def _refresh_token_from(body: RefreshIn | None, request: Request) -> str:
    """API clients send the token in the body; the web app relies on the httpOnly cookie."""
    tok = (body.refresh_token if body else None) or request.cookies.get(REFRESH_COOKIE)
    if not tok:
        raise HTTPException(401, "Not signed in")
    return tok


@router.post("/refresh")
async def refresh(request: Request, response: Response, body: RefreshIn | None = None, db: AsyncSession = Depends(get_db)):
    try:
        payload = decode_token(_refresh_token_from(body, request), "refresh")
    except jwt.PyJWTError:
        raise HTTPException(401, "Invalid refresh token")
    sess = (await db.execute(select(RefreshSession).where(RefreshSession.jti == payload["jti"]))).scalar_one_or_none()
    user = await db.get(User, uuid.UUID(payload["sub"]))
    if not sess or not user or not user.is_active or user.token_version != payload.get("ver"):
        raise HTTPException(401, "Session expired")
    if sess.revoked:
        # Refresh token reuse => likely theft. Revoke every session for this user.
        user.token_version += 1
        await audit(db, "auth.refresh_reuse_detected", actor_user_id=user.id, org_id=user.org_id, ip=client_ip(request))
        await db.commit()
        raise HTTPException(401, "Session expired")
    sess.revoked = True  # rotation
    return await _issue(db, user, request, response)


@router.post("/logout")
async def logout(request: Request, response: Response, body: RefreshIn | None = None, db: AsyncSession = Depends(get_db)):
    response.delete_cookie(REFRESH_COOKIE, path="/api/auth")
    try:
        payload = decode_token((body.refresh_token if body else None) or request.cookies.get(REFRESH_COOKIE) or "", "refresh")
        sess = (await db.execute(select(RefreshSession).where(RefreshSession.jti == payload["jti"]))).scalar_one_or_none()
        if sess:
            sess.revoked = True
    except jwt.PyJWTError:
        pass
    return {"ok": True}


@router.get("/me")
async def me(p: Principal = Depends(get_principal)):
    return user_out(p.user)


class MeUpdate(BaseModel):
    full_name: str | None = Field(default=None, min_length=2, max_length=200)
    notification_prefs: dict | None = None


@router.patch("/me")
async def update_me(body: MeUpdate, p: Principal = Depends(get_principal)):
    if body.full_name:
        p.user.full_name = body.full_name
    if body.notification_prefs is not None:
        p.user.notification_prefs = {**(p.user.notification_prefs or {}), **body.notification_prefs}
    return user_out(p.user)


class PasswordIn(BaseModel):
    current_password: str
    new_password: str
    _pw = field_validator("new_password")(lambda cls, v: _strong(v))


@router.post("/change-password")
async def change_password(body: PasswordIn, request: Request, p: Principal = Depends(get_principal), db: AsyncSession = Depends(get_db)):
    if not verify_password(body.current_password, p.user.password_hash or ""):
        raise HTTPException(400, "Current password is incorrect")
    p.user.password_hash = hash_password(body.new_password)
    p.user.token_version += 1  # sign out other sessions
    await audit(db, "auth.password_changed", actor_user_id=p.id, org_id=p.org_id, ip=client_ip(request))
    return {"ok": True}


class InviteAcceptIn(BaseModel):
    token: str
    password: str
    _pw = field_validator("password")(lambda cls, v: _strong(v))


@router.post("/accept-invite", dependencies=[Depends(auth_rate_limit)])
async def accept_invite(body: InviteAcceptIn, request: Request, response: Response, db: AsyncSession = Depends(get_db)):
    match = (await db.execute(select(User).where(User.password_hash.is_(None), User.is_active.is_(True),
                                                 User.notification_prefs["_invite_token"].astext == body.token))).scalar_one_or_none()
    if not match:
        raise HTTPException(400, "Invalid or used invitation")
    exp = (match.notification_prefs or {}).get("_invite_expires")
    if exp and datetime.fromisoformat(exp) < datetime.now(UTC):
        raise HTTPException(400, "Invitation expired")
    match.password_hash = hash_password(body.password)
    match.email_verified = True
    prefs = dict(match.notification_prefs or {})
    prefs.pop("_invite_token", None)
    prefs.pop("_invite_expires", None)
    match.notification_prefs = prefs
    await db.refresh(match, ["org"])
    await audit(db, "auth.invite_accepted", actor_user_id=match.id, org_id=match.org_id, ip=client_ip(request))
    return await _issue(db, match, request, response)


def make_invite(user: User) -> str:
    tok = random_token(24)
    user.notification_prefs = {**(user.notification_prefs or {}), "_invite_token": tok,
                               "_invite_expires": (datetime.now(UTC) + timedelta(days=7)).isoformat()}
    return tok


@router.get("/export")
async def export_data(p: Principal = Depends(get_principal), db: AsyncSession = Depends(get_db)):
    """GDPR-style data export of everything linked to the user."""
    out = {"user": row(p.user, exclude={"notification_prefs"}), "exported_at": datetime.now(UTC).isoformat()}
    st = (await db.execute(select(Student).where(Student.user_id == p.id))).scalar_one_or_none()
    if st:
        from app.agents.profile_io import profile_to_dict

        prof = (await db.execute(select(CandidateProfile).where(CandidateProfile.student_id == st.id))).scalar_one_or_none()
        out["student"] = row(st)
        out["profile"] = profile_to_dict(prof)
        out["resumes"] = rows((await db.execute(select(Resume).where(Resume.student_id == st.id))).scalars().all(), exclude={"parsed_text"})
        out["resume_versions"] = rows((await db.execute(select(ResumeVersion).where(ResumeVersion.student_id == st.id))).scalars().all())
        out["applications"] = rows((await db.execute(select(Application).where(Application.student_id == st.id))).scalars().all())
        out["consents"] = rows((await db.execute(select(StudentConsent).where(StudentConsent.student_id == st.id))).scalars().all())
    out["notifications"] = rows((await db.execute(select(Notification).where(Notification.user_id == p.id))).scalars().all())
    out["email_accounts"] = rows((await db.execute(select(EmailAccount).where(EmailAccount.user_id == p.id))).scalars().all())
    await audit(db, "privacy.export", actor_user_id=p.id, org_id=p.org_id)
    return out


class DeleteIn(BaseModel):
    password: str
    confirm: Literal["DELETE"]


@router.delete("/me")
async def delete_account(body: DeleteIn, request: Request, p: Principal = Depends(get_principal), db: AsyncSession = Depends(get_db)):
    if not verify_password(body.password, p.user.password_hash or ""):
        raise HTTPException(400, "Password is incorrect")
    if p.role in ("agency_admin", "employer"):
        others = (await db.execute(select(User).where(User.org_id == p.org_id, User.id != p.id, User.deleted_at.is_(None)))).scalars().all()
        if others:
            raise HTTPException(409, "Transfer ownership or remove other team members before deleting this organization")
    st = (await db.execute(select(Student).where(Student.user_id == p.id))).scalar_one_or_none()
    if st:
        for r in (await db.execute(select(Resume).where(Resume.student_id == st.id))).scalars():
            storage.delete(r.storage_key)
        for v in (await db.execute(select(ResumeVersion).where(ResumeVersion.student_id == st.id))).scalars():
            for k in (v.pdf_key, v.docx_key):
                if k:
                    storage.delete(k)
    await audit(db, "privacy.account_deleted", actor_user_id=None, org_id=None, ip=client_ip(request), user_email_sha256=sha256(p.user.email))
    org = await db.get(Organization, p.org_id)
    if org.kind in ("personal",) or p.role in ("agency_admin", "employer"):
        await db.delete(org)  # cascades users, students, profiles, applications, messages ...
    else:
        await db.delete(p.user)
    return {"ok": True}
