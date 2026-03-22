"""Job: send pending email notifications to users.

Fetches users with unsent notifications and delivers each one via SMTP.
A failure on one delivery must not crash the job — it logs and continues.
"""
from db.connection import db_transaction
from services.email_service import send_email
from utils.logger import get_logger

logger = get_logger(__name__)

_NOTIFICATION_QUERY = """
    SELECT u.id, u.email, n.subject, n.body_html, n.id AS notification_id
    FROM notifications n
    JOIN users u ON u.id = n.user_id
    WHERE n.sent_at IS NULL
      AND n.scheduled_at <= datetime('now')
    ORDER BY n.scheduled_at ASC
    LIMIT ?
"""

_MARK_SENT_QUERY = """
    UPDATE notifications SET sent_at = datetime('now') WHERE id = ?
"""

_BATCH_SIZE = 100


def run() -> dict:
    logger.info("Starting send_email_notifications job")
    sent_count = 0
    failure_count = 0

    with db_transaction() as conn:
        pending = conn.execute(_NOTIFICATION_QUERY, (_BATCH_SIZE,)).fetchall()

    logger.info("Found %d pending notifications to send", len(pending))

    for row in pending:
        try:
            send_email(row["email"], row["subject"], row["body_html"])
            with db_transaction() as conn:
                conn.execute(_MARK_SENT_QUERY, (row["notification_id"],))
            sent_count += 1
            logger.debug("Sent notification %s to %s", row["notification_id"], row["email"])
        except Exception as exc:
            logger.error(
                "Failed to send notification %s to %s: %s",
                row["notification_id"],
                row["email"],
                exc,
                exc_info=True,
            )
            failure_count += 1

    logger.info(
        "send_email_notifications job complete — %d sent, %d failed",
        sent_count,
        failure_count,
    )
    return {"sent": sent_count, "failed": failure_count}


if __name__ == "__main__":
    run()
