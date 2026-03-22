import json

from config.settings import settings
from db.connection import db_transaction
from db.queries.billing_queries import update_subscription_status, create_subscription
from utils.logger import get_logger
from utils.security import constant_time_compare

logger = get_logger(__name__)

_HANDLED_EVENTS = {
    "customer.subscription.updated",
    "customer.subscription.deleted",
    "invoice.payment_failed",
    "invoice.payment_succeeded",
}


def handle_stripe_webhook(headers: dict, raw_body: bytes) -> dict:
    signature = headers.get("Stripe-Signature") or headers.get("stripe-signature")
    if not signature:
        return {"error": "Missing Stripe-Signature header.", "status_code": 400}

    if not _verify_stripe_signature(raw_body, signature):
        logger.warning("Stripe webhook signature verification failed.")
        return {"error": "Invalid signature.", "status_code": 401}

    try:
        event = json.loads(raw_body)
    except json.JSONDecodeError:
        return {"error": "Invalid JSON payload.", "status_code": 400}

    event_type = event.get("type")
    if event_type not in _HANDLED_EVENTS:
        return {"message": "Event type not handled.", "status_code": 200}

    logger.info("Processing Stripe webhook event: %s", event_type)

    try:
        _dispatch_event(event_type, event.get("data", {}).get("object", {}))
    except Exception as exc:
        logger.error("Error processing webhook event %s: %s", event_type, exc, exc_info=True)
        return {"error": "Internal processing error.", "status_code": 500}

    return {"message": "OK", "status_code": 200}


def _dispatch_event(event_type: str, obj: dict) -> None:
    stripe_sub_id = obj.get("id")
    if not stripe_sub_id:
        return

    with db_transaction() as conn:
        if event_type == "customer.subscription.updated":
            update_subscription_status(conn, stripe_sub_id, obj.get("status", "active"))
        elif event_type == "customer.subscription.deleted":
            update_subscription_status(conn, stripe_sub_id, "cancelled")
        elif event_type == "invoice.payment_failed":
            sub_id = obj.get("subscription")
            if sub_id:
                update_subscription_status(conn, sub_id, "past_due")
        elif event_type == "invoice.payment_succeeded":
            sub_id = obj.get("subscription")
            if sub_id:
                update_subscription_status(conn, sub_id, "active")


def _verify_stripe_signature(raw_body: bytes, signature_header: str) -> bool:
    try:
        import hashlib
        import hmac
        import time

        parts = dict(item.split("=", 1) for item in signature_header.split(","))
        timestamp = parts.get("t", "")
        sig_v1 = parts.get("v1", "")

        # Replay protection — reject events older than 5 minutes
        if abs(time.time() - float(timestamp)) > 300:
            return False

        signed_payload = f"{timestamp}.{raw_body.decode('utf-8')}"
        expected = hmac.new(
            settings.stripe_webhook_secret.encode("utf-8"),
            signed_payload.encode("utf-8"),
            hashlib.sha256,
        ).hexdigest()

        return constant_time_compare(expected, sig_v1)
    except Exception:
        return False
