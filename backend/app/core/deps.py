"""Request dependencies: authentication, RBAC, tenant scoping, rate limiting."""
import time
import uuid
from dataclasses import dataclass

import jwt
from fastapi import Depends, HTTPException, Request, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.core.db import get_db
from app.core.permissions import AGENCY_ROLES, has_permission
from app.core.redis import get_redis
from app.core.security import decode_token
from app.models import Student, User

bearer = HTTPBearer(auto_error=False)


@dataclass
class Principal:
    user: User

    @property
    def id(self) -> uuid.UUID:
        return self.user.id

    @property
    def org_id(self) -> uuid.UUID:
        return self.user.org_id

    @property
    def role(self) -> str:
        return self.user.role

    @property
    def is_admin(self) -> bool:
        return self.user.role == "super_admin"

    @property
    def is_agency(self) -> bool:
        return self.user.role in AGENCY_ROLES


async def get_principal(
    request: Request,
    creds: HTTPAuthorizationCredentials | None = Depends(bearer),
    db: AsyncSession = Depends(get_db),
) -> Principal:
    token = creds.credentials if creds else request.cookies.get("tp_access")
    if not token:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Not authenticated")
    try:
        payload = decode_token(token, "access")
    except jwt.PyJWTError:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Invalid or expired token")
    user = await db.get(User, uuid.UUID(payload["sub"]))
    if not user or not user.is_active or user.deleted_at:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Account disabled")
    request.state.user_id = user.id
    return Principal(user)


def require(*perms: str):
    async def dep(p: Principal = Depends(get_principal)) -> Principal:
        if not any(has_permission(p.role, perm) for perm in perms):
            raise HTTPException(status.HTTP_403_FORBIDDEN, "Insufficient permissions")
        return p

    return dep


def require_role(*roles: str):
    async def dep(p: Principal = Depends(get_principal)) -> Principal:
        if p.role not in roles and p.role != "super_admin":
            raise HTTPException(status.HTTP_403_FORBIDDEN, "Not available for your role")
        return p

    return dep


async def current_student(p: Principal = Depends(require_role("student")), db: AsyncSession = Depends(get_db)) -> Student:
    st = (await db.execute(select(Student).where(Student.user_id == p.id))).scalar_one_or_none()
    if not st:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Student profile not found")
    return st


async def agency_student(student_id: uuid.UUID, p: Principal, db: AsyncSession) -> Student:
    """Tenant isolation: an agency user can only reach students managed by their own agency."""
    st = await db.get(Student, student_id)
    if not st or (not p.is_admin and st.agency_org_id != p.org_id):
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Student not found")
    return st


def client_ip(request: Request) -> str:
    return request.client.host if request.client else "unknown"


async def _limit(key: str, limit: int, window: int = 60) -> None:
    try:
        r = get_redis()
        bucket = f"rl:{key}:{int(time.time() // window)}"
        n = await r.incr(bucket)
        if n == 1:
            await r.expire(bucket, window + 5)
    except Exception:
        return  # fail open if Redis is down; logged by health checks
    if n > limit:
        raise HTTPException(status.HTTP_429_TOO_MANY_REQUESTS, "Too many requests, slow down")


def _token_subject(request: Request) -> str | None:
    """User id from a valid access token (signature + expiry checked, no DB hit), else None."""
    auth = request.headers.get("authorization", "")
    tok = auth[7:] if auth.lower().startswith("bearer ") else request.cookies.get("tp_access")
    if not tok:
        return None
    try:
        return str(decode_token(tok, "access")["sub"])
    except Exception:
        return None


async def rate_limit(request: Request) -> None:
    """Per-user budget for authenticated calls (so many users behind one office NAT don't share a budget), plus a
    looser per-IP ceiling; anonymous calls are limited per IP."""
    ip = client_ip(request)
    sub = _token_subject(request)
    if sub:
        await _limit(f"user:{sub}", settings.rate_limit_per_minute)
        await _limit(f"ipall:{ip}", settings.rate_limit_per_ip_minute)
    else:
        await _limit(f"ip:{ip}", settings.rate_limit_per_minute)


async def auth_rate_limit(request: Request) -> None:
    await _limit(f"auth:{client_ip(request)}", settings.auth_rate_limit_per_minute)
