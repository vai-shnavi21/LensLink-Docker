"""Razorpay and manually verified UPI checkout endpoints."""
import hashlib
import hmac
import json
import os
import uuid

import requests
from fastapi import APIRouter, Depends, Header, HTTPException, Request
from pydantic import BaseModel, Field

from routes.auth import current_user
from services.database import connection

router = APIRouter(prefix="/billing", tags=["Billing"])
RAZORPAY_API = "https://api.razorpay.com/v1"

CATALOG = {
    "event_pass": {"amount": 79900, "type": "order", "period": "event"},
    "creator_monthly": {"amount": 149900, "type": "subscription", "period": "monthly", "plan_env": "RAZORPAY_PLAN_CREATOR_MONTHLY"},
    "studio_monthly": {"amount": 399900, "type": "subscription", "period": "monthly", "plan_env": "RAZORPAY_PLAN_STUDIO_MONTHLY"},
    "creator_annual": {"amount": 1499000, "type": "subscription", "period": "annual", "plan_env": "RAZORPAY_PLAN_CREATOR_ANNUAL"},
    "studio_annual": {"amount": 3999000, "type": "subscription", "period": "annual", "plan_env": "RAZORPAY_PLAN_STUDIO_ANNUAL"},
}


class CheckoutRequest(BaseModel):
    plan_key: str = Field(pattern="^(event_pass|creator_monthly|studio_monthly|creator_annual|studio_annual)$")


class VerifyRequest(BaseModel):
    plan_key: str = Field(pattern="^(event_pass|creator_monthly|studio_monthly|creator_annual|studio_annual)$")
    razorpay_order_id: str | None = None
    razorpay_subscription_id: str | None = None
    razorpay_payment_id: str
    razorpay_signature: str


class UpiSubmission(BaseModel):
    billing_id: int
    upi_transaction_ref: str = Field(min_length=8, max_length=80, pattern="^[A-Za-z0-9-]+$")


class UpiReview(BaseModel):
    approve: bool


def _config():
    key_id = os.getenv("RAZORPAY_KEY_ID")
    key_secret = os.getenv("RAZORPAY_KEY_SECRET")
    if not key_id or not key_secret:
        raise HTTPException(503, "Payments are not configured. Add Razorpay API keys to the backend environment.")
    return key_id, key_secret


def _razorpay_post(path, payload, key_id, key_secret):
    try:
        response = requests.post(f"{RAZORPAY_API}/{path}", json=payload, auth=(key_id, key_secret), timeout=20)
    except requests.RequestException as exc:
        raise HTTPException(502, "Could not reach Razorpay. Please try again.") from exc
    if not response.ok:
        raise HTTPException(502, "Razorpay could not create checkout. Verify the configured plan and account settings.")
    return response.json()


@router.get("/config")
def payment_config():
    upi_vpa = os.getenv("UPI_VPA", "").strip()
    upi_payee_name = os.getenv("UPI_PAYEE_NAME", "").strip()
    payment_admin_email = os.getenv("PAYMENT_ADMIN_EMAIL", "").strip()
    if upi_vpa and upi_payee_name and payment_admin_email:
        return {"enabled": True, "provider": "upi", "upi_vpa": upi_vpa, "payee_name": upi_payee_name}
    return {"enabled": False, "provider": "upi"}


@router.post("/checkout")
def create_checkout(data: CheckoutRequest, user=Depends(current_user)):
    upi_vpa = os.getenv("UPI_VPA", "").strip()
    upi_payee_name = os.getenv("UPI_PAYEE_NAME", "").strip()
    if not upi_vpa or not upi_payee_name or not os.getenv("PAYMENT_ADMIN_EMAIL", "").strip():
        raise HTTPException(503, "UPI payments are not configured. Set UPI_VPA, UPI_PAYEE_NAME, and PAYMENT_ADMIN_EMAIL in the backend environment.")
    plan = CATALOG[data.plan_key]
    with connection() as db:
        record = db.execute("""INSERT INTO billing_payments
            (user_id,plan_key,billing_period,amount_paise,payment_type,status)
            VALUES(?,?,?,?, 'upi', 'created') RETURNING id""",
            (user["id"], data.plan_key, plan["period"], plan["amount"])).fetchone()
    return {
        "type": "upi",
        "billing_id": record["id"],
        "amount": plan["amount"],
        "currency": "INR",
        "upi_vpa": upi_vpa,
        "payee_name": upi_payee_name,
        "qr_image_url": "/upi-scanner.png",
    }


@router.post("/verify")
def verify_checkout(data: VerifyRequest, user=Depends(current_user)):
    key_id, key_secret = _config()
    plan = CATALOG[data.plan_key]
    if plan["type"] == "order":
        if not data.razorpay_order_id:
            raise HTTPException(400, "Missing payment order ID")
        signing_value = f"{data.razorpay_order_id}|{data.razorpay_payment_id}"
        query = "SELECT id,amount_paise FROM billing_payments WHERE user_id=? AND plan_key=? AND razorpay_order_id=?"
        reference = data.razorpay_order_id
    else:
        if not data.razorpay_subscription_id:
            raise HTTPException(400, "Missing subscription ID")
        signing_value = f"{data.razorpay_payment_id}|{data.razorpay_subscription_id}"
        query = "SELECT id,amount_paise FROM billing_payments WHERE user_id=? AND plan_key=? AND razorpay_subscription_id=?"
        reference = data.razorpay_subscription_id

    with connection() as db:
        payment = db.execute(query, (user["id"], data.plan_key, reference)).fetchone()
    if not payment:
        raise HTTPException(404, "Checkout was not found for this account")

    expected = hmac.new(key_secret.encode(), signing_value.encode(), hashlib.sha256).hexdigest()
    if not hmac.compare_digest(expected, data.razorpay_signature):
        raise HTTPException(400, "Payment signature could not be verified")

    if plan["type"] == "order":
        try:
            response = requests.get(f"{RAZORPAY_API}/payments/{data.razorpay_payment_id}", auth=(key_id, key_secret), timeout=20)
        except requests.RequestException as exc:
            raise HTTPException(502, "Could not confirm payment status with Razorpay") from exc
        provider_payment = response.json() if response.ok else {}
        if not response.ok or provider_payment.get("order_id") != data.razorpay_order_id or provider_payment.get("amount") != payment["amount_paise"] or not provider_payment.get("captured"):
            raise HTTPException(402, "Payment is not captured yet. Please wait and check your plan status.")
        with connection() as db:
            db.execute("UPDATE billing_payments SET status='paid',razorpay_payment_id=?,updated_at=CURRENT_TIMESTAMP WHERE id=?", (data.razorpay_payment_id, payment["id"]))
        return {"status": "paid", "plan_key": data.plan_key}

    with connection() as db:
        db.execute("UPDATE billing_payments SET status='authorized',razorpay_payment_id=?,updated_at=CURRENT_TIMESTAMP WHERE id=? AND status='created'", (data.razorpay_payment_id, payment["id"]))
    return {"status": "processing", "message": "Your recurring payment authorization is being confirmed. Plan access updates when Razorpay confirms activation."}


@router.post("/submit-upi")
def submit_upi_payment(data: UpiSubmission, user=Depends(current_user)):
    try:
        with connection() as db:
            row = db.execute("""UPDATE billing_payments SET upi_transaction_ref=?,status='pending_verification',updated_at=CURRENT_TIMESTAMP
                WHERE id=? AND user_id=? AND payment_type='upi' AND status='created'
                RETURNING id,plan_key""", (data.upi_transaction_ref.strip(), data.billing_id, user["id"])).fetchone()
    except Exception as exc:
        from psycopg.errors import UniqueViolation
        if isinstance(exc, UniqueViolation):
            raise HTTPException(409, "This UPI transaction reference was already submitted") from exc
        raise
    if not row:
        raise HTTPException(404, "Payment request was not found or has already been submitted")
    return {"status": "pending_verification", "message": "UPI reference received. Your plan will be activated after payment is verified."}


def _require_payment_admin(user):
    admin_email = os.getenv("PAYMENT_ADMIN_EMAIL", "").strip().lower()
    if not admin_email or user.get("email", "").lower() != admin_email:
        raise HTTPException(403, "Payment review is not enabled for this account")


@router.get("/admin/pending")
def pending_upi_payments(user=Depends(current_user)):
    _require_payment_admin(user)
    with connection() as db:
        rows = db.execute("""SELECT bp.id,bp.user_id,bp.plan_key,bp.billing_period,bp.amount_paise,
            bp.upi_transaction_ref,bp.created_at,u.email,u.full_name
            FROM billing_payments bp JOIN users u ON u.id=bp.user_id
            WHERE bp.payment_type='upi' AND bp.status='pending_verification'
            ORDER BY bp.created_at ASC""").fetchall()
    return {"payments": [dict(row) for row in rows]}


@router.post("/admin/{billing_id}/review")
def review_upi_payment(billing_id: int, data: UpiReview, user=Depends(current_user)):
    _require_payment_admin(user)
    new_status = "active" if data.approve else "rejected"
    with connection() as db:
        row = db.execute("""UPDATE billing_payments SET status=?,verified_by=?,verified_at=CURRENT_TIMESTAMP,updated_at=CURRENT_TIMESTAMP
            WHERE id=? AND payment_type='upi' AND status='pending_verification'
            RETURNING id,status,plan_key""", (new_status, user["id"], billing_id)).fetchone()
    if not row:
        raise HTTPException(404, "Pending UPI payment was not found")
    return {"status": row["status"], "plan_key": row["plan_key"]}


@router.get("/status")
def billing_status(user=Depends(current_user)):
    with connection() as db:
        active = db.execute("""SELECT plan_key,billing_period,status,created_at
            FROM billing_payments WHERE user_id=? AND status IN ('paid','active')
            ORDER BY created_at DESC LIMIT 1""", (user["id"],)).fetchone()
        pending = db.execute("""SELECT plan_key,status FROM billing_payments
            WHERE user_id=? AND status IN ('authorized','pending_verification')
            ORDER BY created_at DESC LIMIT 1""", (user["id"],)).fetchone()
    return {"active_plan": dict(active) if active else None, "pending": dict(pending) if pending else None}


@router.post("/webhook")
async def razorpay_webhook(request: Request, x_razorpay_signature: str = Header(default="")):
    webhook_secret = os.getenv("RAZORPAY_WEBHOOK_SECRET")
    if not webhook_secret:
        raise HTTPException(503, "Razorpay webhook secret is not configured")
    body = await request.body()
    expected = hmac.new(webhook_secret.encode(), body, hashlib.sha256).hexdigest()
    if not x_razorpay_signature or not hmac.compare_digest(expected, x_razorpay_signature):
        raise HTTPException(400, "Invalid webhook signature")
    try:
        event = json.loads(body)
    except json.JSONDecodeError as exc:
        raise HTTPException(400, "Invalid webhook payload") from exc

    event_name = event.get("event")
    sub_entity = event.get("payload", {}).get("subscription", {}).get("entity", {})
    payment_entity = event.get("payload", {}).get("payment", {}).get("entity", {})
    subscription_id = sub_entity.get("id") or payment_entity.get("subscription_id")
    order_id = payment_entity.get("order_id")
    payment_id = payment_entity.get("id")

    if subscription_id:
        statuses = {"subscription.activated": "active", "subscription.charged": "active", "subscription.cancelled": "cancelled", "subscription.halted": "halted", "subscription.paused": "paused", "subscription.resumed": "active"}
        new_status = statuses.get(event_name)
        if new_status:
            with connection() as db:
                db.execute("""UPDATE billing_payments SET status=?,
                    razorpay_payment_id=COALESCE(?,razorpay_payment_id),updated_at=CURRENT_TIMESTAMP
                    WHERE razorpay_subscription_id=?""", (new_status, payment_id, subscription_id))
    elif order_id and event_name == "order.paid":
        with connection() as db:
            db.execute("""UPDATE billing_payments SET status='paid',razorpay_payment_id=COALESCE(?,razorpay_payment_id),updated_at=CURRENT_TIMESTAMP
                WHERE razorpay_order_id=?""", (payment_id, order_id))
    return {"status": "ok"}
