"""
All SQL queries for billing / subscription tables.
Rules:
  - Always use parameterised queries (? placeholders).
  - Never use f-strings or string concatenation to build SQL.
"""
import sqlite3
from typing import Optional
from db.models.subscription import Subscription


def get_subscription_by_tenant(
    conn: sqlite3.Connection, tenant_id: str
) -> Optional[Subscription]:
    row = conn.execute(
        "SELECT * FROM subscriptions WHERE tenant_id = ? ORDER BY created_at DESC LIMIT 1",
        (tenant_id,),
    ).fetchone()
    return Subscription.from_row(row) if row else None


def get_past_due_subscriptions(conn: sqlite3.Connection) -> list[Subscription]:
    rows = conn.execute(
        "SELECT * FROM subscriptions WHERE status = 'past_due'",
    ).fetchall()
    return [Subscription.from_row(r) for r in rows]


def update_subscription_status(
    conn: sqlite3.Connection, subscription_id: str, new_status: str
) -> None:
    conn.execute(
        "UPDATE subscriptions SET status = ? WHERE id = ?",
        (new_status, subscription_id),
    )
