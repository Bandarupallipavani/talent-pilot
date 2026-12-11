"""Focus mode (student self-commitment).

The student chooses prep windows, the few apps that stay usable during them, and what counts as "today's prep done"
(InterviewForge plan tasks, DSA problems, practice minutes). The TalentPilot Focus Android app blocks other apps during
those windows until the day's prep is done. An emergency unlock is always available on the phone; it is logged with
the student's reason and shown in their history here. Nobody but the student can see or change these settings.

Phone auth mirrors the browser extension: a short-lived pairing code from the web app is exchanged for a long-lived
token (only its SHA-256 is stored) that works on /focus/device/* and nowhere else.
"""
import json
import re
import secrets
import uuid
from datetime import UTC, datetime, timedelta
from typing import Literal

from fastapi import APIRouter, Depends, Header, HTTPException
from pydantic import BaseModel, Field, field_validator, model_validator
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.db import get_db
from app.core.deps import auth_rate_limit, current_student
from app.core.redis import get_redis
from app.models import FocusDevice, FocusEvent, FocusPlan, Student
from app.services import focus as svc
from app.services.events import audit
from app.services.text import sha256

router = APIRouter(prefix="/focus", tags=["focus"])

TOKEN_DAYS = 180
CODE_TTL = 600
PROGRESS_TTL = 30
_CODE_ALPHABET = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789"
_HHMM = re.compile(r"^(?:[01]\d|2[0-3]):[0-5]\d$|^24:00$")
_PACKAGE = re.compile(r"^[A-Za-z][A-Za-z0-9_]*(\.[A-Za-z0-9_]+)+$")


# ------------------------------------------------------------------ helpers
def _plan_out(p: FocusPlan) -> dict:
    return {"enabled": p.enabled, "timezone": p.timezone, "windows": p.windows or [], "require_plan_tasks": p.require_plan_tasks,
            "min_dsa_problems": p.min_dsa_problems, "min_study_minutes": p.min_study_minutes, "allowed_apps": p.allowed_apps or [],
            "emergency_minutes": p.emergency_minutes, "updated_at": p.updated_at}


async def _plan(db: AsyncSession, st: Student, create: bool = False) -> FocusPlan:
    p = (await db.execute(select(FocusPlan).where(FocusPlan.student_id == st.id))).scalar_one_or_none()
    if p is None:
        p = FocusPlan(student_id=st.id, enabled=False, timezone="Asia/Kolkata",
                      windows=[{"days": [0, 1, 2, 3, 4, 5, 6], "start": "07:00", "end": "09:00"},
                               {"days": [0, 1, 2, 3, 4, 5, 6], "start": "19:00", "end": "21:00"}],
                      require_plan_tasks=True, min_dsa_problems=2, min_study_minutes=0, allowed_apps=[], emergency_minutes=15)
        if create:
            db.add(p)
            await db.flush()
    return p


async def _progress(st: Student, plan: FocusPlan) -> dict | None:
    day = svc.local_day(plan)
    key = f"focusprog:{st.user_id}:{day.isoformat()}"
    r = get_redis()
    if (hit := await r.get(key)) is not None:
        return json.loads(hit)
    prog = await svc.fetch_progress(st.user_id, day)
    if prog is not None:
        await r.set(key, json.dumps(prog), ex=PROGRESS_TTL)
    return prog


def _event_out(e: FocusEvent, labels: dict) -> dict:
    return {"id": str(e.id), "kind": e.kind, "reason": e.reason, "minutes": e.minutes, "detail": e.detail,
            "occurred_at": e.occurred_at, "device": labels.get(e.device_id)}


def _log(db, st: Student, kind: str, *, device_id=None, reason=None, minutes=None, detail=None, occurred_at=None, client_id=None):
    now = datetime.now(UTC)
    db.add(FocusEvent(student_id=st.id, device_id=device_id, kind=kind, reason=reason, minutes=minutes, detail=detail or {},
                      occurred_at=occurred_at or now, created_at=now, client_id=client_id))


# ------------------------------------------------------------------ web app (student session)
@router.get("")
async def overview(st: Student = Depends(current_student), db: AsyncSession = Depends(get_db)):
    plan = await _plan(db, st)
    devices = (await db.execute(select(FocusDevice).where(FocusDevice.student_id == st.id, FocusDevice.revoked_at.is_(None))
                                .order_by(FocusDevice.created_at.desc()))).scalars().all()
    labels = {d.id: d.label for d in devices}
    events = (await db.execute(select(FocusEvent).where(FocusEvent.student_id == st.id)
                               .order_by(FocusEvent.occurred_at.desc()).limit(40))).scalars().all()
    now = datetime.now(UTC)
    return {
        "plan": _plan_out(plan),
        "saved": plan.id is not None and plan.created_at is not None,
        "status": svc.evaluate(plan, await _progress(st, plan)),
        "devices": [{"id": str(d.id), "label": d.label, "created_at": d.created_at, "last_seen_at": d.last_seen_at,
                     "blocking_active": d.blocking_active, "app_version": d.app_version, "expired": d.expires_at < now} for d in devices],
        "events": [_event_out(e, labels) for e in events],
    }


class Window(BaseModel):
    days: list[int] = Field(min_length=1, max_length=7)
    start: str
    end: str

    @field_validator("days")
    @classmethod
    def _days(cls, v):
        if any(d < 0 or d > 6 for d in v):
            raise ValueError("days are 0 (Monday) to 6 (Sunday)")
        return sorted(set(v))

    @model_validator(mode="after")
    def _times(self):
        if not _HHMM.match(self.start) or not _HHMM.match(self.end) or self.start == "24:00":
            raise ValueError("times are HH:MM (24-hour)")
        if svc._minutes(self.end) - svc._minutes(self.start) < 15:
            raise ValueError("a window must end at least 15 minutes after it starts, on the same day")
        return self


class PlanIn(BaseModel):
    enabled: bool
    timezone: str = Field(max_length=64)
    windows: list[Window] = Field(max_length=8)
    require_plan_tasks: bool
    min_dsa_problems: int = Field(ge=0, le=20)
    min_study_minutes: int = Field(ge=0, le=600)
    emergency_minutes: int = Field(ge=5, le=60)

    @model_validator(mode="after")
    def _check(self):
        if not svc.valid_zone(self.timezone):
            raise ValueError("unknown time zone")
        self.timezone = svc.canonical_zone(self.timezone)
        if not (self.require_plan_tasks or self.min_dsa_problems or self.min_study_minutes):
            raise ValueError("choose at least one thing that unlocks your phone (plan tasks, DSA problems or practice minutes)")
        if self.enabled and not self.windows:
            raise ValueError("add at least one prep window before turning focus mode on")
        return self


@router.put("/plan")
async def save_plan(body: PlanIn, st: Student = Depends(current_student), db: AsyncSession = Depends(get_db)):
    plan = await _plan(db, st, create=True)
    before = _plan_out(plan)
    was_active = plan.enabled and svc.active_window(plan.windows or [], datetime.now(UTC).astimezone(svc.zone(plan.timezone))) is not None
    plan.enabled, plan.timezone = body.enabled, body.timezone
    plan.windows = [w.model_dump() for w in body.windows]
    plan.require_plan_tasks, plan.min_dsa_problems, plan.min_study_minutes = body.require_plan_tasks, body.min_dsa_problems, body.min_study_minutes
    plan.emergency_minutes = body.emergency_minutes
    after = _plan_out(plan)
    changed = sorted(k for k in after if k not in ("updated_at", "allowed_apps") and before[k] != after[k])
    if changed:
        # Changing the rules is always allowed; it's recorded so the student's history shows it next to unlocks.
        _log(db, st, "settings_changed", detail={"changed": changed, "during_window": was_active})
    await audit(db, "focus.plan_saved", actor_user_id=st.user_id, org_id=st.org_id, target_type="focus_plan", target_id=plan.id, changed=changed)
    return _plan_out(plan)


@router.post("/pairing-code")
async def pairing_code(st: Student = Depends(current_student)):
    code = "".join(secrets.choice(_CODE_ALPHABET) for _ in range(8))
    await get_redis().set(f"focuspair:{code}", str(st.id), ex=CODE_TTL)
    return {"code": f"{code[:4]}-{code[4:]}", "expires_in": CODE_TTL}


@router.delete("/devices/{did}")
async def revoke(did: uuid.UUID, st: Student = Depends(current_student), db: AsyncSession = Depends(get_db)):
    d = await db.get(FocusDevice, did)
    if not d or d.student_id != st.id or d.revoked_at:
        raise HTTPException(404, "Phone not found")
    d.revoked_at = datetime.now(UTC)
    _log(db, st, "phone_disconnected", device_id=d.id, detail={"label": d.label})
    await audit(db, "focus.device_revoked", actor_user_id=st.user_id, org_id=st.org_id, target_type="focus_device", target_id=d.id)
    return {"ok": True}


# ------------------------------------------------------------------ phone
class PairIn(BaseModel):
    code: str = Field(min_length=8, max_length=12)
    label: str = Field(default="Android phone", max_length=120)


@router.post("/device/pair", dependencies=[Depends(auth_rate_limit)])
async def pair(body: PairIn, db: AsyncSession = Depends(get_db)):
    code = body.code.upper().replace("-", "").replace(" ", "")
    sid = await get_redis().getdel(f"focuspair:{code}")
    if not sid:
        raise HTTPException(400, "That code is invalid or has expired. Create a new one in TalentPilot → Focus mode.")
    st = await db.get(Student, uuid.UUID(sid if isinstance(sid, str) else sid.decode()))
    if not st or not st.user.is_active:
        raise HTTPException(400, "That code is invalid or has expired.")
    token = "tpf_" + secrets.token_urlsafe(32)
    d = FocusDevice(student_id=st.id, token_hash=sha256(token), label=body.label.strip() or "Android phone",
                    expires_at=datetime.now(UTC) + timedelta(days=TOKEN_DAYS))
    db.add(d)
    await db.flush()
    _log(db, st, "phone_connected", device_id=d.id, detail={"label": d.label})
    await audit(db, "focus.device_paired", actor_user_id=st.user_id, org_id=st.org_id, target_type="focus_device", target_id=d.id)
    return {"token": token, "device_id": str(d.id), "student": {"full_name": st.user.full_name}}


async def device_auth(authorization: str = Header(default=""), db: AsyncSession = Depends(get_db)) -> tuple[FocusDevice, Student]:
    if not authorization.startswith("Focus "):
        raise HTTPException(401, "Focus app token required")
    d = (await db.execute(select(FocusDevice).where(FocusDevice.token_hash == sha256(authorization[6:].strip())))).scalar_one_or_none()
    if not d or d.revoked_at or d.expires_at < datetime.now(UTC):
        raise HTTPException(401, "This phone is no longer connected. Pair it again from TalentPilot → Focus mode.")
    st = await db.get(Student, d.student_id)
    if not st or not st.user.is_active:
        raise HTTPException(401, "Account unavailable")
    return d, st


Device = Depends(device_auth)


class DeviceEvent(BaseModel):
    client_id: str = Field(min_length=8, max_length=64, pattern=r"^[A-Za-z0-9_-]+$")
    kind: Literal["emergency_unlock"]
    reason: str = Field(min_length=3, max_length=500)
    minutes: int = Field(ge=1, le=60)
    occurred_at: datetime


class SyncIn(BaseModel):
    blocking_active: bool
    app_version: str | None = Field(default=None, max_length=40)
    events: list[DeviceEvent] = Field(default_factory=list, max_length=50)


@router.post("/device/sync")
async def sync(body: SyncIn, who: tuple = Device, db: AsyncSession = Depends(get_db)):
    """The phone's check-in: report whether blocking is switched on, upload queued events, get the current rules + status."""
    d, st = who
    now = datetime.now(UTC)
    if d.blocking_active is not None and d.blocking_active != body.blocking_active:
        _log(db, st, "protection_on" if body.blocking_active else "protection_off", device_id=d.id)
    d.blocking_active, d.app_version, d.last_seen_at = body.blocking_active, body.app_version, now

    accepted = []
    for e in body.events:
        exists = (await db.execute(select(FocusEvent.id).where(FocusEvent.device_id == d.id, FocusEvent.client_id == e.client_id))).first()
        if not exists:
            # The phone's clock decides when it happened, but never in the future.
            _log(db, st, e.kind, device_id=d.id, reason=e.reason.strip(), minutes=e.minutes, occurred_at=min(e.occurred_at, now), client_id=e.client_id)
        accepted.append(e.client_id)
    try:
        await db.flush()
    except IntegrityError:  # a concurrent retry of the same batch already stored it
        await db.rollback()
        raise HTTPException(409, "Retry")

    plan = await _plan(db, st)
    return {
        "server_time": now,
        "accepted_events": accepted,
        "plan": {k: v for k, v in _plan_out(plan).items() if k != "updated_at"} | {"saved": plan.created_at is not None},
        "status": svc.evaluate(plan, await _progress(st, plan), now),
    }


class AppsIn(BaseModel):
    apps: list[dict] = Field(max_length=5)

    @field_validator("apps")
    @classmethod
    def _apps(cls, v):
        out, seen = [], set()
        for a in v:
            pkg, label = str(a.get("package", "")), str(a.get("label", ""))[:80].strip()
            if not _PACKAGE.match(pkg) or len(pkg) > 200:
                raise ValueError(f"not an Android package name: {pkg[:60]}")
            if pkg not in seen:
                seen.add(pkg)
                out.append({"package": pkg, "label": label or pkg})
        return out


@router.put("/device/allowed-apps")
async def allowed_apps(body: AppsIn, who: tuple = Device, db: AsyncSession = Depends(get_db)):
    """Allowed apps are chosen on the phone (only it knows what's installed)."""
    d, st = who
    plan = await _plan(db, st, create=True)
    if [a["package"] for a in plan.allowed_apps or []] != [a["package"] for a in body.apps]:
        _log(db, st, "allowed_apps_changed", device_id=d.id, detail={"apps": [a["label"] for a in body.apps]})
    plan.allowed_apps = body.apps
    return {"allowed_apps": plan.allowed_apps}
