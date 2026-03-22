"""Job: retry Stripe payments for all past_due subscriptions.

Runs on a schedule (e.g. every 6 hours via cron or a task queue).
A failure on one subscription must not prevent others from being retried.
"""
from db.connection import db_transaction
from db.queries.billing_queries import get_past_due_subscriptions
from services.billing_service import retry_payment
from utils.logger import get_logger

logger = get_logger(__name__)


def run() -> dict:
    logger.info("Starting retry_failed_payments job")
    success_count = 0
    failure_count = 0

    with db_transaction() as conn:
        subscriptions = get_past_due_subscriptions(conn)

    logger.info("Found %d past-due subscriptions to retry", len(subscriptions))

    for sub in subscriptions:
        try:
            retried = retry_payment(sub.stripe_subscription_id)
            if retried:
                logger.info("Payment retry succeeded for subscription %s", sub.id)
                success_count += 1
            else:
                logger.warning("Payment retry returned False for subscription %s", sub.id)
                failure_count += 1
        except Exception as exc:
            logger.error(
                "Unhandled error retrying payment for subscription %s: %s",
                sub.id,
                exc,
                exc_info=True,
            )
            failure_count += 1

    logger.info(
        "retry_failed_payments job complete — %d succeeded, %d failed",
        success_count,
        failure_count,
    )
    return {"success": success_count, "failed": failure_count}


if __name__ == "__main__":
    run()
