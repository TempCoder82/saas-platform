import sqlite3
import uuid
from datetime import datetime, timezone
from typing import Optional

from db.models.subscription import Subscription
from utils.logger import get_logger

logger = get_logger(__name__)


def get_subscription_by_tenant(
    conn: sqlite3.Connection, tenant_id: str
) -> Optional[Subscription]:
    row = conn.execute(
        "SELECT * FROM subscriptions WHERE tenant_id = ? ORDER BY created_at DESC LIMIT 1",
        (tenant_id,),
    ).fetchone()
    return Subscription.from_row(row) if row else None


def create_subscription(
    conn: sqlite3.Connection,
    tenant_id: str,
    stripe_subscription_id: str,
    plan: str,
    status: str,
    period_start: datetime,
    period_end: datetime,
) -> Subscription:
    sub_id = str(uuid.uuid4())
    now = datetime.now(tz=timezone.utc).isoformat()
    conn.execute(
        """
        INSERT INTO subscriptions
            (id, tenant_id, stripe_subscription_id, status, plan,
             current_period_start, current_period_end, created_at, updated_at)
        VALUES
            (?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (
            sub_id,
            tenant_id,
            stripe_subscription_id,
            status,
            plan,
            period_start.isoformat(),
            period_end.isoformat(),
            now,
            now,
        ),
    )
    logger.info("Created subscription %s for tenant %s", sub_id, tenant_id)
    return get_subscription_by_tenant(conn, tenant_id)


def update_subscription_status(
    conn: sqlite3.Connection,
    stripe_subscription_id: str,
    status: str,
    period_start: Optional[datetime] = None,
    period_end: Optional[datetime] = None,
) -> bool:
    now = datetime.now(tz=timezone.utc).isoformat()
    if period_start and period_end:
        cursor = conn.execute(
            """
            UPDATE subscriptions
            SET status = ?, current_period_start = ?, current_period_end = ?, updated_at = ?
            WHERE stripe_subscription_id = ?
            """,
            (status, period_start.isoformat(), period_end.isoformat(), now, stripe_subscription_id),
        )
    else:
        cursor = conn.execute(
            "UPDATE subscriptions SET status = ?, updated_at = ? WHERE stripe_subscription_id = ?",
            (status, now, stripe_subscription_id),
        )
    return cursor.rowcount > 0


def get_past_due_subscriptions(conn: sqlite3.Connection) -> list[Subscription]:
    rows = conn.execute(
        "SELECT * FROM subscriptions WHERE status = 'past_due' ORDER BY updated_at ASC",
    ).fetchall()
    return [Subscription.from_row(r) for r in rows]


def cancel_subscription(
    conn: sqlite3.Connection, stripe_subscription_id: str
) -> bool:
    now = datetime.now(tz=timezone.utc).isoformat()
    cursor = conn.execute(
        """
        UPDATE subscriptions
        SET status = 'cancelled', cancelled_at = ?, updated_at = ?
        WHERE stripe_subscription_id = ?
        """,
        (now, now, stripe_subscription_id),
    )
    return cursor.rowcount > 0
