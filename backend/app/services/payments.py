"""Razorpay payment gateway (Orders API + checkout signature verification + webhooks).
Requires RAZORPAY_KEY_ID / RAZORPAY_KEY_SECRET (and RAZORPAY_WEBHOOK_SECRET for webhooks)."""
import hashlib
import hmac

import httpx

from app.core.config import settings


class PaymentsNotConfigured(RuntimeError):
    pass


def configured() -> bool:
    return bool(settings.razorpay_key_id and settings.razorpay_key_secret)


async def create_order(amount_minor: int, currency: str, receipt: str, notes: dict) -> dict:
    if not configured():
        raise PaymentsNotConfigured("Razorpay is not configured (RAZORPAY_KEY_ID / RAZORPAY_KEY_SECRET).")
    async with httpx.AsyncClient(timeout=30, auth=(settings.razorpay_key_id, settings.razorpay_key_secret)) as c:
        r = await c.post("https://api.razorpay.com/v1/orders",
                         json={"amount": amount_minor, "currency": currency, "receipt": receipt[:40], "notes": notes})
        r.raise_for_status()
        return r.json()


def verify_checkout_signature(order_id: str, payment_id: str, signature: str) -> bool:
    expected = hmac.new(settings.razorpay_key_secret.encode(), f"{order_id}|{payment_id}".encode(), hashlib.sha256).hexdigest()
    return hmac.compare_digest(expected, signature)


def verify_webhook(body: bytes, signature: str) -> bool:
    if not settings.razorpay_webhook_secret:
        return False
    expected = hmac.new(settings.razorpay_webhook_secret.encode(), body, hashlib.sha256).hexdigest()
    return hmac.compare_digest(expected, signature)
