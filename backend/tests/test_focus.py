"""Focus mode: prep windows, what unlocks the phone, phone pairing and the event log."""
import uuid
from datetime import UTC, datetime
from types import SimpleNamespace
from zoneinfo import ZoneInfo

import pytest

from app.services import focus as svc
from tests.conftest import register

IST = ZoneInfo("Asia/Kolkata")
WEEKDAYS = [0, 1, 2, 3, 4]


def plan(**kw):
    base = {"enabled": True, "timezone": "Asia/Kolkata", "windows": [{"days": WEEKDAYS, "start": "07:00", "end": "09:00"},
                                                                      {"days": [5, 6], "start": "10:00", "end": "24:00"}],
            "require_plan_tasks": True, "min_dsa_problems": 2, "min_study_minutes": 0}
    return SimpleNamespace(**(base | kw))


def at(y, mo, d, h, mi):  # local IST time -> aware UTC datetime
    return datetime(y, mo, d, h, mi, tzinfo=IST).astimezone(UTC)


PROG_DONE = {"linked": True, "plan": {"tasks": [{"title": "Study Arrays", "minutes": 30, "done": True}]}, "dsa_solved": 3, "study_seconds": 4000}
PROG_PART = {"linked": True, "plan": {"tasks": [{"title": "Study Arrays", "minutes": 30, "done": True},
                                                {"title": "Practice Graphs", "minutes": 20, "done": False}]}, "dsa_solved": 1, "study_seconds": 600}


def test_windows_respect_weekday_bounds_and_time_zone():
    p = plan()
    # Friday 2026-12-04 07:30 IST is inside; 09:00 is the (exclusive) end; Saturday morning only from 10:00.
    assert svc.evaluate(p, PROG_PART, at(2026, 12, 4, 7, 30))["in_window"]
    assert not svc.evaluate(p, PROG_PART, at(2026, 12, 4, 9, 0))["in_window"]
    assert not svc.evaluate(p, PROG_PART, at(2026, 12, 5, 8, 0))["in_window"]
    s = svc.evaluate(p, PROG_PART, at(2026, 12, 5, 23, 59))
    assert s["in_window"] and s["window"]["end"].startswith("2026-12-06T00:00")
    # 01:30 UTC Friday is 07:00 IST Friday: the plan's time zone decides, not the server's.
    assert svc.evaluate(p, PROG_PART, datetime(2026, 12, 4, 1, 30, tzinfo=UTC))["in_window"]
    assert svc.evaluate(p, PROG_PART, at(2026, 12, 4, 9, 0))["next_window_start"] == "2026-12-05T10:00:00+05:30"


def test_locked_until_every_requirement_is_met():
    p = plan()
    s = svc.evaluate(p, PROG_PART, at(2026, 12, 4, 7, 30))
    assert s["locked"] and not s["complete"]
    assert [(i["key"], i["done"], i["detail"]) for i in s["items"]] == [("plan_tasks", False, "1 of 2 tasks done"), ("dsa", False, "1 of 2 solved")]
    s = svc.evaluate(p, PROG_DONE, at(2026, 12, 4, 7, 30))
    assert s["complete"] and not s["locked"]
    # Outside a window nothing is locked, and a disabled plan never locks.
    assert not svc.evaluate(p, PROG_PART, at(2026, 12, 4, 12, 0))["locked"]
    assert not svc.evaluate(plan(enabled=False), PROG_PART, at(2026, 12, 4, 7, 30))["locked"]
    # Practice minutes as an extra requirement.
    s = svc.evaluate(plan(min_study_minutes=90), PROG_DONE, at(2026, 12, 4, 7, 30))
    assert s["items"][-1] == {"key": "study", "label": "Practise for 90 minutes", "done": False, "detail": "66 of 90 minutes"}


def test_unknown_progress_never_unlocks():
    p = plan()
    for prog, needle in ((None, "Couldn't reach"), ({"linked": False}, "link your practice account"),
                         ({"linked": True, "plan": None, "dsa_solved": 5}, "No study plan for today")):
        s = svc.evaluate(p, prog, at(2026, 12, 4, 7, 30))
        assert s["locked"] and not s["complete"]
        assert needle in s["items"][0]["detail"]
    # Plan tasks not required, DSA met: unlocked even without a study plan.
    assert svc.evaluate(plan(require_plan_tasks=False), {"linked": True, "plan": None, "dsa_solved": 2}, at(2026, 12, 4, 7, 30))["complete"]


# ------------------------------------------------------------------ API
WINDOW_ALL_DAY = [{"days": [0, 1, 2, 3, 4, 5, 6], "start": "00:00", "end": "24:00"}]
GOOD = {"enabled": True, "timezone": "Asia/Kolkata", "windows": WINDOW_ALL_DAY, "require_plan_tasks": True,
        "min_dsa_problems": 2, "min_study_minutes": 0, "emergency_minutes": 15}


async def _pair(c, s, label="Pixel 8") -> dict:
    code = (await c.post("/focus/pairing-code", headers=s["headers"])).json()["code"]
    r = await c.post("/focus/device/pair", json={"code": code, "label": label})
    assert r.status_code == 200, r.text
    assert (await c.post("/focus/device/pair", json={"code": code})).status_code == 400  # single use
    return {"Authorization": f"Focus {r.json()['token']}"}


@pytest.mark.integration
async def test_focus_plan_validation_and_defaults(app_client):
    c = app_client
    s = await register(c)
    o = (await c.get("/focus", headers=s["headers"])).json()
    assert o["plan"]["enabled"] is False and o["saved"] is False and o["devices"] == [] and o["events"] == []
    bad = [
        GOOD | {"require_plan_tasks": False, "min_dsa_problems": 0, "min_study_minutes": 0},  # nothing to unlock with
        GOOD | {"timezone": "Mars/Olympus"},
        GOOD | {"windows": [{"days": [0], "start": "09:00", "end": "08:00"}]},  # crosses midnight / backwards
        GOOD | {"windows": [{"days": [7], "start": "09:00", "end": "10:00"}]},
        GOOD | {"windows": []},  # enabled without a window
        GOOD | {"emergency_minutes": 0},
    ]
    for b in bad:
        assert (await c.put("/focus/plan", json=b, headers=s["headers"])).status_code == 422, b
    r = await c.put("/focus/plan", json=GOOD | {"timezone": "Asia/Calcutta"}, headers=s["headers"])  # what Chrome reports in India
    assert r.status_code == 200 and r.json()["windows"] == WINDOW_ALL_DAY and r.json()["timezone"] == "Asia/Kolkata"
    o = (await c.get("/focus", headers=s["headers"])).json()
    assert o["saved"] and o["events"][0]["kind"] == "settings_changed"
    # Agencies / employers have no access to a student's focus settings.
    a = await register(c, "agency")
    assert (await c.get("/focus", headers=a["headers"])).status_code == 403


@pytest.mark.integration
async def test_phone_locks_until_prep_done_and_logs_emergency_unlocks(app_client, monkeypatch):
    from app.core.redis import get_redis

    c = app_client
    s = await register(c)
    assert (await c.put("/focus/plan", json=GOOD, headers=s["headers"])).status_code == 200
    ph = await _pair(c, s)

    progress = {"value": PROG_PART}

    async def fake(user_id, day):
        return progress["value"]

    monkeypatch.setattr(svc, "fetch_progress", fake)

    async def sync(**kw):
        await get_redis().flushdb()  # progress is cached for 30s
        r = await c.post("/focus/device/sync", json={"blocking_active": True, "app_version": "0.1.0"} | kw, headers=ph)
        assert r.status_code == 200, r.text
        return r.json()

    st = await sync()
    assert st["status"]["locked"] and st["status"]["in_window"] and st["plan"]["emergency_minutes"] == 15

    # Allowed apps come from the phone; bad package names are refused; at most 5.
    apps = [{"package": "com.google.android.apps.messaging", "label": "Messages"}, {"package": "com.android.chrome", "label": "Chrome"}]
    assert (await c.put("/focus/device/allowed-apps", json={"apps": apps}, headers=ph)).status_code == 200
    assert (await c.put("/focus/device/allowed-apps", json={"apps": [{"package": "not a package"}]}, headers=ph)).status_code == 422
    assert (await c.put("/focus/device/allowed-apps", json={"apps": [{"package": f"com.x.a{i}"} for i in range(6)]}, headers=ph)).status_code == 422
    assert (await sync())["plan"]["allowed_apps"] == apps

    # Emergency unlock: logged with the reason, and retries of the same event are stored once.
    ev = {"client_id": "evt_" + uuid.uuid4().hex, "kind": "emergency_unlock", "reason": "Call from college placement cell",
          "minutes": 15, "occurred_at": datetime.now(UTC).isoformat()}
    assert (await sync(events=[ev]))["accepted_events"] == [ev["client_id"]]
    assert (await sync(events=[ev]))["accepted_events"] == [ev["client_id"]]
    bad_ev = ev | {"client_id": "evt_" + uuid.uuid4().hex, "reason": ""}
    assert (await c.post("/focus/device/sync", json={"blocking_active": True, "events": [bad_ev]}, headers=ph)).status_code == 422

    # Switching blocking off in Android settings shows up in the history.
    await sync(blocking_active=False)
    await sync(blocking_active=True)

    progress["value"] = PROG_DONE
    st = await sync()
    assert st["status"]["complete"] and not st["status"]["locked"]

    o = (await c.get("/focus", headers=s["headers"])).json()
    kinds = [e["kind"] for e in o["events"]]
    assert kinds.count("emergency_unlock") == 1 and "protection_off" in kinds and "protection_on" in kinds and "phone_connected" in kinds
    unlock = next(e for e in o["events"] if e["kind"] == "emergency_unlock")
    assert unlock["reason"] == "Call from college placement cell" and unlock["device"] == "Pixel 8"
    assert o["devices"][0]["blocking_active"] is True and o["devices"][0]["app_version"] == "0.1.0"


@pytest.mark.integration
async def test_phone_token_is_scoped_and_revocable(app_client):
    c = app_client
    s, other = await register(c), await register(c)
    ph = await _pair(c, s)
    # The phone token only works on /focus/device/*; session tokens don't work there.
    assert (await c.get("/focus", headers=ph)).status_code == 401
    assert (await c.get("/extension/me", headers=ph)).status_code == 401
    assert (await c.post("/focus/device/sync", json={"blocking_active": True}, headers=s["headers"])).status_code == 401
    dev = (await c.get("/focus", headers=s["headers"])).json()["devices"][0]
    # Another student can't see or revoke it.
    assert (await c.get("/focus", headers=other["headers"])).json()["devices"] == []
    assert (await c.delete(f"/focus/devices/{dev['id']}", headers=other["headers"])).status_code == 404
    assert (await c.delete(f"/focus/devices/{dev['id']}", headers=s["headers"])).status_code == 200
    r = await c.post("/focus/device/sync", json={"blocking_active": True}, headers=ph)
    assert r.status_code == 401 and "Pair it again" in r.json()["detail"]
