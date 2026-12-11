"""Connected accounts: LinkedIn (OpenID Connect identity) and GitHub (public repositories for the Learning agent)."""
import uuid
from datetime import UTC, datetime, timedelta

import httpx
from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import RedirectResponse
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.agents import orchestrator
from app.core.config import settings
from app.core.db import get_db
from app.core.deps import current_student
from app.core.redis import get_redis
from app.core.security import encrypt, random_token
from app.models import ConnectedAccount, Student, User
from app.services import github, linkedin
from app.services.events import audit

router = APIRouter(prefix="/connections", tags=["connections"])
PROVIDERS = {"linkedin": linkedin, "github": github}
# Where the browser goes back to after the provider's consent screen (never an arbitrary URL).
RETURN_PATHS = {"/student/referrals", "/student/learning", "/settings"}


def account_out(a: ConnectedAccount | None) -> dict | None:
    if a is None:
        return None
    return {"id": str(a.id), "provider": a.provider, "username": a.username, "display_name": a.display_name, "email": a.email,
            "avatar_url": a.avatar_url, "profile_url": a.profile_url, "status": a.status, "scopes": a.scopes or [],
            "verified": bool((a.data or {}).get("verified", a.access_token_enc is not None)),
            "connected_at": a.created_at.isoformat() if a.created_at else None,
            "last_sync_at": a.last_sync_at.isoformat() if a.last_sync_at else None}


async def _account(db, user_id, provider) -> ConnectedAccount | None:
    return (await db.execute(select(ConnectedAccount).where(ConnectedAccount.user_id == user_id,
                                                            ConnectedAccount.provider == provider))).scalar_one_or_none()


@router.get("")
async def list_connections(st: Student = Depends(current_student), db: AsyncSession = Depends(get_db)):
    return {
        "linkedin": {"configured": linkedin.configured(), "account": account_out(await _account(db, st.user_id, "linkedin")),
                     "notes": ["LinkedIn sign-in confirms your LinkedIn identity. LinkedIn doesn't let apps read your connections "
                               "or send messages, so you import your connections from LinkedIn's data export and send referral "
                               "messages yourself."]},
        "github": {"configured": github.configured(), "server_token": bool(settings.github_token),
                   "account": account_out(await _account(db, st.user_id, "github"))},
    }


@router.get("/{provider}/start")
async def start(provider: str, return_to: str = "/settings", st: Student = Depends(current_student)):
    mod = PROVIDERS.get(provider)
    if mod is None:
        raise HTTPException(404, "Unknown provider")
    if not mod.configured():
        raise HTTPException(503, f"{provider.title()} sign-in is not configured on this server. See docs/INTEGRATIONS.md.")
    state = random_token(24)
    await get_redis().set(f"oauth:{provider}:{state}", f"{st.user_id}|{return_to if return_to in RETURN_PATHS else '/settings'}", ex=600)
    return {"auth_url": mod.auth_url(state)}


@router.get("/{provider}/callback")
async def callback(provider: str, code: str | None = None, state: str | None = None, error: str | None = None,
                   db: AsyncSession = Depends(get_db)):
    if provider not in PROVIDERS:
        raise HTTPException(404, "Unknown provider")
    bound = await get_redis().getdel(f"oauth:{provider}:{state}") if state else None
    if not bound:
        return RedirectResponse(f"{settings.frontend_url}/settings?tab=connections&connect_error=expired")
    uid, back = bound.split("|", 1)
    dest = f"{settings.frontend_url}{back}"
    sep = "&" if "?" in dest else "?"
    if error or not code:
        return RedirectResponse(f"{dest}{sep}connect_error={provider}")
    user = await db.get(User, uuid.UUID(uid))
    try:
        info = await PROVIDERS[provider].exchange_code(code)
    except (httpx.HTTPError, KeyError, github.GitHubError):
        return RedirectResponse(f"{dest}{sep}connect_error={provider}")
    ext_id = info["sub"] if provider == "linkedin" else info["id"]
    # One external account can back only one TalentPilot user.
    other = (await db.execute(select(ConnectedAccount).where(ConnectedAccount.provider == provider,
                                                             ConnectedAccount.provider_user_id == ext_id,
                                                             ConnectedAccount.user_id != user.id))).scalar_one_or_none()
    if other is not None:
        return RedirectResponse(f"{dest}{sep}connect_error={provider}_in_use")
    acct = await _account(db, user.id, provider) or ConnectedAccount(user_id=user.id, provider=provider, data={})
    db.add(acct)
    acct.provider_user_id, acct.status, acct.scopes = ext_id, "connected", info["scopes"]
    acct.access_token_enc = encrypt(info["access_token"])
    acct.data = {**(acct.data or {}), "verified": True}
    if provider == "linkedin":
        acct.display_name, acct.email, acct.avatar_url = info["name"], info["email"], info["picture"]
        acct.token_expires_at = datetime.now(UTC) + timedelta(seconds=info["expires_in"])
    else:
        acct.username, acct.display_name, acct.avatar_url, acct.profile_url = info["login"], info["name"], info["avatar_url"], info["html_url"]
    await db.flush()
    await audit(db, f"{provider}.connected", actor_user_id=user.id, org_id=user.org_id, target_type="connected_account", target_id=acct.id)
    if provider == "github":
        st = (await db.execute(select(Student).where(Student.user_id == user.id))).scalar_one()
        await orchestrator.enqueue(db, "github_analysis", {"student_id": st.id}, org_id=st.org_id, user_id=user.id,
                                   idempotency_key=f"gh:{st.id}:{int(datetime.now(UTC).timestamp() // 60)}")
    return RedirectResponse(f"{dest}{sep}connected={provider}")


class GitHubUsernameIn(BaseModel):
    login: str = Field(min_length=1, max_length=39, pattern=r"^[A-Za-z0-9](?:[A-Za-z0-9-]{0,38})$")


@router.post("/github/username")
async def link_github_username(body: GitHubUsernameIn, st: Student = Depends(current_student), db: AsyncSession = Depends(get_db)):
    """Link public repositories by username when GitHub sign-in isn't configured. Marked unverified: the findings only
    shape learning suggestions and are never presented as evidence of the student's own work."""
    acct = await _account(db, st.user_id, "github")
    if acct is not None and acct.access_token_enc:
        raise HTTPException(409, "GitHub is already connected with sign-in; disconnect it first to switch accounts.")
    try:
        async with github.Client() as gh:
            u = await gh.get(f"/users/{body.login}")
    except (httpx.HTTPError, github.GitHubError) as e:
        raise HTTPException(502, f"Couldn't reach GitHub: {e}") from None
    if not u:
        raise HTTPException(404, f"There's no GitHub user called {body.login}.")
    acct = acct or ConnectedAccount(user_id=st.user_id, provider="github", data={})
    db.add(acct)
    acct.provider_user_id, acct.username, acct.display_name = str(u["id"]), u["login"], u.get("name")
    acct.avatar_url, acct.profile_url, acct.status, acct.scopes = u.get("avatar_url"), u.get("html_url"), "connected", []
    acct.data = {**(acct.data or {}), "verified": False}
    await db.flush()
    await audit(db, "github.linked_by_username", actor_user_id=st.user_id, org_id=st.org_id, target_type="connected_account", target_id=acct.id)
    rid = await orchestrator.enqueue(db, "github_analysis", {"student_id": st.id}, org_id=st.org_id, user_id=st.user_id,
                                     idempotency_key=f"gh:{st.id}:{int(datetime.now(UTC).timestamp() // 60)}")
    return {"account": account_out(acct), "workflow_run_id": str(rid) if rid else None}


@router.delete("/{provider}")
async def disconnect(provider: str, st: Student = Depends(current_student), db: AsyncSession = Depends(get_db)):
    acct = await _account(db, st.user_id, provider)
    if acct is None:
        raise HTTPException(404, "Not connected")
    await db.delete(acct)  # the stored token and the GitHub analysis go with it
    await audit(db, f"{provider}.disconnected", actor_user_id=st.user_id, org_id=st.org_id, target_type="connected_account", target_id=acct.id)
    return {"ok": True}
