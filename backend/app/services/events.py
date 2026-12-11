"""Cross-cutting side effects: audit log, usage metering, notifications (DB + realtime fan-out)."""
import json
import logging
import uuid
from datetime import UTC, datetime

from sqlalchemy.dialects.postgresql import insert as pg_insert
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.redis import get_redis
from app.models import APIUsage, AuditLog, Notification

log = logging.getLogger("talentpilot.events")


async def audit(db: AsyncSession, action: str, *, actor_user_id=None, actor_agent: str | None = None, org_id=None,
                target_type: str | None = None, target_id=None, ip: str | None = None, **detail) -> None:
    db.add(AuditLog(at=datetime.now(UTC), action=action, actor_user_id=actor_user_id, actor_agent=actor_agent,
                    org_id=org_id, target_type=target_type, target_id=str(target_id) if target_id else None, ip=ip,
                    detail=json.loads(json.dumps(detail, default=str))))


async def usage(db: AsyncSession, kind: str, *, org_id=None, user_id=None, agent: str | None = None, units: int = 1,
                credits: int = 0, input_tokens: int = 0, output_tokens: int = 0, cost_usd: float = 0.0) -> None:
    db.add(APIUsage(at=datetime.now(UTC), org_id=org_id, user_id=user_id, kind=kind, agent=agent, units=units,
                    credits=credits, input_tokens=input_tokens, output_tokens=output_tokens, cost_usd=cost_usd))


def _notif_payload(n: Notification) -> dict:
    return {"id": str(n.id), "kind": n.kind, "title": n.title, "body": n.body, "data": n.data,
            "priority": n.priority, "read_at": None, "created_at": (n.created_at or datetime.now(UTC)).isoformat()}


async def notify(db: AsyncSession, user_id: uuid.UUID, kind: str, title: str, body: str = "", *, data: dict | None = None,
                 priority: str = "normal", dedupe_key: str | None = None) -> Notification | None:
    """Persist a notification (idempotent on dedupe_key) and publish it for realtime delivery."""
    values = dict(id=uuid.uuid4(), user_id=user_id, kind=kind, title=title[:300], body=body, data=data or {},
                  priority=priority, dedupe_key=dedupe_key, created_at=datetime.now(UTC), updated_at=datetime.now(UTC))
    stmt = pg_insert(Notification).values(**values)
    if dedupe_key:
        stmt = stmt.on_conflict_do_nothing(index_elements=["dedupe_key"])
    res = await db.execute(stmt.returning(Notification.id))
    if res.scalar_one_or_none() is None:
        return None  # duplicate
    n = Notification(**values)
    await publish(user_id, {"type": "notification", "notification": _notif_payload(n)})
    return n


async def publish(user_id: uuid.UUID, message: dict) -> None:
    try:
        await get_redis().publish(f"user:{user_id}", json.dumps(message, default=str))
    except Exception as e:  # realtime is best-effort; the DB row is the source of truth
        log.warning("realtime publish failed: %s", e)
