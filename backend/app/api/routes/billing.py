import json
import uuid
from datetime import UTC, datetime, timedelta

from fastapi import APIRouter, Depends, Header, HTTPException, Request
from pydantic import BaseModel
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.common import row, rows
from app.core.db import get_db
from app.core.deps import Principal, get_principal
from app.models import APIUsage, Payment, Subscription, SubscriptionPlan
from app.services import payments
from app.services.events import audit

router = APIRouter(prefix="/billing", tags=["billing"])

AUDIENCE = {"student": "student", "agency_admin": "agency", "recruiter": "agency", "employer": "employer"}


@router.get("/plans")
async def plans(db: AsyncSession = Depends(get_db)):
    return rows((await db.execute(select(SubscriptionPlan).where(SubscriptionPlan.is_active.is_(True)).order_by(SubscriptionPlan.sort_order))).scalars().all())


@router.get("/subscription")
async def my_subscription(p: Principal = Depends(get_principal), db: AsyncSession = Depends(get_db)):
    sub = (await db.execute(select(Subscription).where(Subscription.org_id == p.org_id))).scalar_one_or_none()
    plan = await db.get(SubscriptionPlan, sub.plan_id) if sub else None
    since = sub.current_period_start if sub else datetime.now(UTC) - timedelta(days=30)
    used = dict((await db.execute(select(APIUsage.kind, func.coalesce(func.sum(APIUsage.units), 0)).where(
        APIUsage.org_id == p.org_id, APIUsage.at >= since).group_by(APIUsage.kind))).all())
    credits_used = (await db.execute(select(func.coalesce(func.sum(APIUsage.credits), 0)).where(
        (APIUsage.org_id == p.org_id) | (APIUsage.user_id == p.id), APIUsage.at >= since))).scalar_one()
    pays = (await db.execute(select(Payment).where(Payment.org_id == p.org_id).order_by(Payment.created_at.desc()).limit(50))).scalars().all()
    return {"subscription": row(sub) if sub else None, "plan": row(plan) if plan else None, "usage": used,
            "credits_used": int(credits_used), "payments": rows(pays, exclude={"raw"}), "gateway_configured": payments.configured()}


class CheckoutIn(BaseModel):
    plan_code: str


@router.post("/checkout")
async def checkout(body: CheckoutIn, p: Principal = Depends(get_principal), db: AsyncSession = Depends(get_db)):
    if p.role not in ("student", "agency_admin", "employer"):
        raise HTTPException(403, "Only account owners can change plans")
    plan = (await db.execute(select(SubscriptionPlan).where(SubscriptionPlan.code == body.plan_code, SubscriptionPlan.is_active.is_(True)))).scalar_one_or_none()
    if not plan or plan.audience != AUDIENCE.get(p.role):
        raise HTTPException(404, "Plan not available for your account type")
    if plan.price_minor == 0:
        await activate(db, p.org_id, plan)
        return {"activated": True}
    try:
        order = await payments.create_order(plan.price_minor, plan.currency, f"tp-{p.org_id.hex[:12]}-{plan.code}",
                                            {"org_id": str(p.org_id), "plan": plan.code})
    except payments.PaymentsNotConfigured as e:
        raise HTTPException(503, str(e))
    db.add(Payment(org_id=p.org_id, plan_id=plan.id, provider_order_id=order["id"], amount_minor=plan.price_minor,
                   currency=plan.currency, status="created", raw=order))
    from app.core.config import settings

    return {"provider": "razorpay", "key_id": settings.razorpay_key_id, "order_id": order["id"], "amount": plan.price_minor,
            "currency": plan.currency, "name": "TalentPilot AI", "description": plan.name}


async def activate(db: AsyncSession, org_id, plan: SubscriptionPlan) -> Subscription:
    now = datetime.now(UTC)
    sub = (await db.execute(select(Subscription).where(Subscription.org_id == org_id))).scalar_one_or_none()
    if sub is None:
        sub = Subscription(org_id=org_id, plan_id=plan.id, current_period_start=now, current_period_end=now + timedelta(days=30))
        db.add(sub)
    sub.plan_id, sub.status, sub.cancel_at_period_end = plan.id, "active", False
    sub.current_period_start, sub.current_period_end, sub.credits_remaining = now, now + timedelta(days=30), plan.ai_credits
    await audit(db, "billing.plan_activated", org_id=org_id, plan=plan.code)
    return sub


class VerifyIn(BaseModel):
    razorpay_order_id: str
    razorpay_payment_id: str
    razorpay_signature: str


@router.post("/verify")
async def verify(body: VerifyIn, p: Principal = Depends(get_principal), db: AsyncSession = Depends(get_db)):
    pay = (await db.execute(select(Payment).where(Payment.provider_order_id == body.razorpay_order_id, Payment.org_id == p.org_id))).scalar_one_or_none()
    if not pay:
        raise HTTPException(404, "Order not found")
    if not payments.verify_checkout_signature(body.razorpay_order_id, body.razorpay_payment_id, body.razorpay_signature):
        pay.status = "failed"
        raise HTTPException(400, "Payment signature verification failed")
    pay.status, pay.provider_payment_id = "paid", body.razorpay_payment_id
    await activate(db, p.org_id, await db.get(SubscriptionPlan, pay.plan_id))
    return {"ok": True}


@router.post("/webhook/razorpay")
async def webhook(request: Request, x_razorpay_signature: str = Header(default=""), db: AsyncSession = Depends(get_db)):
    body = await request.body()
    if not payments.verify_webhook(body, x_razorpay_signature):
        raise HTTPException(400, "Invalid signature")
    evt = json.loads(body)
    ent = evt.get("payload", {}).get("payment", {}).get("entity", {})
    pay = (await db.execute(select(Payment).where(Payment.provider_order_id == ent.get("order_id")))).scalar_one_or_none()
    if pay and evt.get("event") == "payment.captured" and pay.status != "paid":
        pay.status, pay.provider_payment_id = "paid", ent.get("id")
        await activate(db, pay.org_id, await db.get(SubscriptionPlan, pay.plan_id))
    elif pay and evt.get("event") == "payment.failed":
        pay.status = "failed"
    return {"ok": True}


@router.post("/cancel")
async def cancel(p: Principal = Depends(get_principal), db: AsyncSession = Depends(get_db)):
    sub = (await db.execute(select(Subscription).where(Subscription.org_id == p.org_id))).scalar_one_or_none()
    if not sub:
        raise HTTPException(404, "No subscription")
    sub.cancel_at_period_end = True
    return row(sub)


async def check_credits(db: AsyncSession, org_id: uuid.UUID, needed: int = 1) -> None:
    sub = (await db.execute(select(Subscription).where(Subscription.org_id == org_id))).scalar_one_or_none()
    if sub and sub.credits_remaining < needed:
        raise HTTPException(402, "AI credits exhausted for this billing period. Upgrade your plan to continue.")
    if sub:
        sub.credits_remaining -= needed
