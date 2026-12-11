import asyncio
import json
import uuid
from datetime import UTC, datetime

import jwt
from fastapi import APIRouter, Depends, HTTPException, WebSocket, WebSocketDisconnect
from sqlalchemy import func, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.common import paginate, row
from app.core.config import settings
from app.core.db import SessionLocal, get_db
from app.core.deps import Principal, get_principal
from app.core.redis import get_redis
from app.core.security import decode_token
from app.models import Notification, User, WorkflowRun

router = APIRouter(tags=["notifications"])


@router.get("/workflows/{wid}")
async def workflow_status(wid: uuid.UUID, p: Principal = Depends(get_principal), db: AsyncSession = Depends(get_db)):
    """Status of a workflow run, for any role: visible to the user who started it, members of its organization,
    and super admins."""
    w = await db.get(WorkflowRun, wid)
    if not w or not (w.user_id == p.id or (w.org_id and w.org_id == p.org_id) or p.role == "super_admin"):
        raise HTTPException(404, "Workflow not found")
    return row(w)


@router.get("/notifications")
async def list_notifications(page: int = 1, size: int = 30, unread_only: bool = False, kind: str | None = None,
                             p: Principal = Depends(get_principal), db: AsyncSession = Depends(get_db)):
    q = select(Notification).where(Notification.user_id == p.id)
    if unread_only:
        q = q.where(Notification.read_at.is_(None))
    if kind:
        q = q.where(Notification.kind == kind)
    return await paginate(db, q.order_by(Notification.created_at.desc()), page, size)


@router.get("/notifications/unread-count")
async def unread_count(p: Principal = Depends(get_principal), db: AsyncSession = Depends(get_db)):
    n = (await db.execute(select(func.count()).select_from(Notification).where(Notification.user_id == p.id,
                                                                              Notification.read_at.is_(None)))).scalar_one()
    return {"unread": n}


@router.post("/notifications/{nid}/read")
async def mark_read(nid: uuid.UUID, p: Principal = Depends(get_principal), db: AsyncSession = Depends(get_db)):
    n = await db.get(Notification, nid)
    if not n or n.user_id != p.id:
        raise HTTPException(404, "Notification not found")
    n.read_at = n.read_at or datetime.now(UTC)
    return {"ok": True}


@router.post("/notifications/{nid}/unread")
async def mark_unread(nid: uuid.UUID, p: Principal = Depends(get_principal), db: AsyncSession = Depends(get_db)):
    n = await db.get(Notification, nid)
    if not n or n.user_id != p.id:
        raise HTTPException(404, "Notification not found")
    n.read_at = None
    return {"ok": True}


@router.post("/notifications/read-all")
async def read_all(p: Principal = Depends(get_principal), db: AsyncSession = Depends(get_db)):
    await db.execute(update(Notification).where(Notification.user_id == p.id, Notification.read_at.is_(None))
                     .values(read_at=datetime.now(UTC)))
    return {"ok": True}


@router.get("/config/public")
async def public_config():
    return {"vapid_public_key": settings.vapid_public_key or None, "llm_enabled": settings.llm_available}


@router.websocket("/ws")
async def ws(websocket: WebSocket):
    """Realtime channel. Auth: first message must be {"type":"auth","token":"<access token>"} (keeps tokens out of URLs/logs)."""
    await websocket.accept()
    try:
        first = await asyncio.wait_for(websocket.receive_json(), timeout=10)
        payload = decode_token(first.get("token", ""), "access")
        async with SessionLocal() as db:
            user = await db.get(User, uuid.UUID(payload["sub"]))
        if not user or not user.is_active:
            raise ValueError("inactive")
    except (TimeoutError, jwt.PyJWTError, ValueError, KeyError, json.JSONDecodeError):
        await websocket.close(code=4401)
        return
    except WebSocketDisconnect:
        return
    pubsub = get_redis().pubsub()
    await pubsub.subscribe(f"user:{user.id}")
    await websocket.send_json({"type": "ready"})

    async def pump():
        async for msg in pubsub.listen():
            if msg.get("type") == "message":
                await websocket.send_text(msg["data"])

    async def keepalive():
        while True:
            data = await websocket.receive_text()
            if data == "ping":
                await websocket.send_text('{"type":"pong"}')

    tasks = [asyncio.create_task(pump()), asyncio.create_task(keepalive())]
    try:
        await asyncio.wait(tasks, return_when=asyncio.FIRST_COMPLETED)
    except WebSocketDisconnect:
        pass
    finally:
        for t in tasks:
            t.cancel()
        await pubsub.unsubscribe()
        await pubsub.aclose()
