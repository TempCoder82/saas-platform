from config.settings import settings
from utils.logger import get_logger

logger = get_logger(__name__)


def create_billing_portal_session(tenant_id: str) -> str:
    """Create a Stripe Billing Portal session URL for the given tenant.

    In production this calls the Stripe API. Here we delegate to a thin
    wrapper so the rest of the codebase never imports stripe directly.
    """
    try:
        import stripe  # type: ignore[import]

        stripe.api_key = settings.stripe_secret_key
        session = stripe.billing_portal.Session.create(
            customer=tenant_id,
            return_url="https://app.example.com/billing",
        )
        return session.url
    except ImportError:
        logger.warning("stripe package not installed; returning stub URL")
        return f"https://billing.stripe.com/stub/{tenant_id}"


def get_plan_price_id(plan: str) -> str:
    price_ids = {
        "starter": "price_starter",
        "pro": "price_pro",
        "enterprise": "price_enterprise",
    }
    price_id = price_ids.get(plan)
    if not price_id:
        raise ValueError(f"Unknown plan: {plan!r}")
    return price_id


def retry_payment(stripe_subscription_id: str) -> bool:
    try:
        import stripe  # type: ignore[import]

        stripe.api_key = settings.stripe_secret_key
        invoice = stripe.Invoice.retrieve(
            stripe_subscription_id,
            expand=["subscription"],
        )
        invoice.pay()
        logger.info("Retried payment for subscription %s", stripe_subscription_id)
        return True
    except ImportError:
        logger.warning("stripe package not installed; payment retry skipped")
        return False
    except Exception as exc:
        logger.error("Failed to retry payment for %s: %s", stripe_subscription_id, exc)
        return False
