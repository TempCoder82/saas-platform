from api.auth.middleware import require_auth, require_role, AuthError
from db.connection import db_transaction
from db.queries.billing_queries import (
    get_subscription_by_tenant,
    cancel_subscription,
)
from services.billing_service import create_billing_portal_session
from utils.logger import get_logger

logger = get_logger(__name__)


def handle_get_subscription(headers: dict) -> dict:
    payload = require_auth(headers)

    with db_transaction() as conn:
        sub = get_subscription_by_tenant(conn, payload["tenant_id"])

    if not sub:
        return {"error": "No subscription found.", "status_code": 404}

    return {"subscription": sub.to_dict(), "status_code": 200}


def handle_cancel_subscription(headers: dict, body: dict) -> dict:
    payload = require_auth(headers)
    require_role(payload, "admin")

    stripe_sub_id: str = body.get("stripe_subscription_id", "").strip()
    if not stripe_sub_id:
        return {"error": "stripe_subscription_id is required.", "status_code": 400}

    with db_transaction() as conn:
        sub = get_subscription_by_tenant(conn, payload["tenant_id"])
        if not sub or sub.stripe_subscription_id != stripe_sub_id:
            return {"error": "Subscription not found.", "status_code": 404}

        success = cancel_subscription(conn, stripe_sub_id)

    if not success:
        return {"error": "Failed to cancel subscription.", "status_code": 500}

    logger.info(
        "Admin %s cancelled subscription %s for tenant %s",
        payload["sub"],
        stripe_sub_id,
        payload["tenant_id"],
    )
    return {"message": "Subscription cancelled.", "status_code": 200}


def handle_billing_portal(headers: dict) -> dict:
    payload = require_auth(headers)
    require_role(payload, "admin")

    with db_transaction() as conn:
        sub = get_subscription_by_tenant(conn, payload["tenant_id"])

    if not sub:
        return {"error": "No active subscription.", "status_code": 404}

    portal_url = create_billing_portal_session(sub.tenant_id)
    return {"portal_url": portal_url, "status_code": 200}
