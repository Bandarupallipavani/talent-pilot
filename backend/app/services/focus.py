"""Focus mode: prep windows, today's requirements and whether the phone should be locked right now.

The phone keeps its own copy of the schedule so blocking works offline; the server is the source of truth for
"today's prep is done", which it learns from InterviewForge (plan tasks, DSA problems solved, study time).
"""
import logging
import secrets
from dataclasses import dataclass
from datetime import UTC, date, datetime, time, timedelta
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

import httpx
import jwt

from app.core.config import settings

log = logging.getLogger(__name__)
DAY_NAMES = ("Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun")


# Browsers (ICU) still report some zones by their pre-2014 names, e.g. Chrome says "Asia/Calcutta" for India, and some
# system tz databases (Ubuntu without tzdata-legacy) don't ship those aliases. Store the current name instead.
LEGACY_ZONES = {
    "Asia/Calcutta": "Asia/Kolkata", "Asia/Katmandu": "Asia/Kathmandu", "Asia/Saigon": "Asia/Ho_Chi_Minh", "Asia/Rangoon": "Asia/Yangon",
    "Asia/Dacca": "Asia/Dhaka", "Asia/Thimbu": "Asia/Thimphu", "Asia/Ulan_Bator": "Asia/Ulaanbaatar", "Asia/Macao": "Asia/Macau",
    "Europe/Kiev": "Europe/Kyiv", "Atlantic/Faeroe": "Atlantic/Faroe", "America/Godthab": "America/Nuuk",
    "America/Buenos_Aires": "America/Argentina/Buenos_Aires", "America/Indianapolis": "America/Indiana/Indianapolis",
    "America/Louisville": "America/Kentucky/Louisville", "Pacific/Truk": "Pacific/Chuuk", "Pacific/Ponape": "Pacific/Pohnpei",
    "Pacific/Enderbury": "Pacific/Kanton", "Africa/Asmera": "Africa/Asmara",
}


def canonical_zone(name: str) -> str:
    return LEGACY_ZONES.get(name, name)


def zone(name: str) -> ZoneInfo:
    try:
        return ZoneInfo(canonical_zone(name))
    except (ZoneInfoNotFoundError, ValueError):
        return ZoneInfo("UTC")


def valid_zone(name: str) -> bool:
    try:
        ZoneInfo(canonical_zone(name))
        return True
    except (ZoneInfoNotFoundError, ValueError):
        return False


def _minutes(hhmm: str) -> int:
    h, m = hhmm.split(":")
    return int(h) * 60 + int(m)


@dataclass
class WindowHit:
    start: datetime
    end: datetime


def active_window(windows: list[dict], now_local: datetime) -> WindowHit | None:
    """The window covering `now_local`, if any. Windows never cross midnight (end > start, end may be 24:00)."""
    m = now_local.hour * 60 + now_local.minute
    day0 = datetime.combine(now_local.date(), time(0), tzinfo=now_local.tzinfo)
    for w in windows:
        if now_local.weekday() in w["days"] and _minutes(w["start"]) <= m < _minutes(w["end"]):
            return WindowHit(day0 + timedelta(minutes=_minutes(w["start"])), day0 + timedelta(minutes=_minutes(w["end"])))
    return None


def next_window_start(windows: list[dict], now_local: datetime) -> datetime | None:
    m = now_local.hour * 60 + now_local.minute
    for add in range(8):
        d = now_local.date() + timedelta(days=add)
        day0 = datetime.combine(d, time(0), tzinfo=now_local.tzinfo)
        starts = sorted(_minutes(w["start"]) for w in windows if d.weekday() in w["days"] and (add or _minutes(w["start"]) > m))
        if starts:
            return day0 + timedelta(minutes=starts[0])
    return None


def requirement_items(plan, progress: dict | None) -> list[dict]:
    """One row per active requirement: {key, label, done, detail}. Unknown progress never counts as done."""
    items: list[dict] = []
    p = progress or {}
    unreachable = progress is None
    not_linked = progress is not None and not p.get("linked")

    def status(done: bool, detail: str):
        if unreachable:
            return False, "Couldn't reach the practice area to check. Try again in a minute."
        if not_linked:
            return False, "Open Interview prep → Practice area once in TalentPilot to link your practice account."
        return done, detail

    if plan.require_plan_tasks:
        tasks = (p.get("plan") or {}).get("tasks")
        if not unreachable and not not_linked and tasks is None:
            items.append({"key": "plan_tasks", "label": "Today's study-plan tasks", "done": False,
                          "detail": "No study plan for today. Set a goal in the practice area to get a daily plan."})
        else:
            tasks = tasks or []
            n_done = sum(1 for t in tasks if t.get("done"))
            done, detail = status(n_done == len(tasks), f"{n_done} of {len(tasks)} tasks done" if tasks else "Nothing planned today")
            items.append({"key": "plan_tasks", "label": "Today's study-plan tasks", "done": done, "detail": detail,
                          "tasks": [{"title": t.get("title"), "minutes": t.get("minutes"), "done": bool(t.get("done"))} for t in tasks][:20]})
    if plan.min_dsa_problems > 0:
        n = int(p.get("dsa_solved") or 0)
        done, detail = status(n >= plan.min_dsa_problems, f"{min(n, plan.min_dsa_problems)} of {plan.min_dsa_problems} solved")
        items.append({"key": "dsa", "label": f"Solve {plan.min_dsa_problems} DSA problem{'s' if plan.min_dsa_problems != 1 else ''}",
                      "done": done, "detail": detail})
    if plan.min_study_minutes > 0:
        mins = int(p.get("study_seconds") or 0) // 60
        done, detail = status(mins >= plan.min_study_minutes, f"{min(mins, plan.min_study_minutes)} of {plan.min_study_minutes} minutes")
        items.append({"key": "study", "label": f"Practise for {plan.min_study_minutes} minutes", "done": done, "detail": detail})
    return items


def evaluate(plan, progress: dict | None, now: datetime | None = None) -> dict:
    tz = zone(plan.timezone)
    now_local = (now or datetime.now(UTC)).astimezone(tz)
    items = requirement_items(plan, progress)
    complete = bool(items) and all(i["done"] for i in items)
    win = active_window(plan.windows or [], now_local)
    nxt = next_window_start(plan.windows or [], now_local)
    return {
        "date": now_local.date().isoformat(),
        "timezone": plan.timezone,
        "enabled": plan.enabled,
        "in_window": win is not None,
        "window": {"start": win.start.isoformat(), "end": win.end.isoformat()} if win else None,
        "next_window_start": nxt.isoformat() if nxt else None,
        "progress_available": progress is not None,
        "items": items,
        "complete": complete,
        "locked": bool(plan.enabled and win is not None and not complete),
    }


def local_day(plan, now: datetime | None = None) -> date:
    return (now or datetime.now(UTC)).astimezone(zone(plan.timezone)).date()


async def fetch_progress(user_id, day: date) -> dict | None:
    """Today's practice progress from InterviewForge (server to server). None when it can't be reached or isn't set up."""
    if not settings.forge_sso_secret:
        return None
    now = datetime.now(UTC)
    token = jwt.encode({"iss": "talentpilot", "aud": "interviewforge-internal", "sub": str(user_id), "iat": now,
                        "exp": now + timedelta(seconds=60), "jti": secrets.token_urlsafe(12)}, settings.forge_sso_secret, algorithm="HS256")
    try:
        async with httpx.AsyncClient(timeout=5) as c:
            r = await c.get(f"{settings.forge_url.rstrip('/')}/api/internal/focus-progress", params={"day": day.isoformat()},
                            headers={"Authorization": f"Bearer {token}"})
        if r.status_code != 200:
            log.warning("focus progress: InterviewForge returned %s", r.status_code)
            return None
        return r.json()
    except (httpx.HTTPError, ValueError) as e:
        log.warning("focus progress: InterviewForge unreachable: %s", e)
        return None
