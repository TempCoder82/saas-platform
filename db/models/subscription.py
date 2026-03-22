from __future__ import annotations

import sqlite3
from dataclasses import dataclass
from datetime import datetime
from typing import Optional


@dataclass
class Subscription:
    id: str
    tenant_id: str
    stripe_subscription_id: str
    status: str
    plan: str
    current_period_start: datetime
    current_period_end: datetime
    created_at: datetime
    updated_at: datetime
    cancelled_at: Optional[datetime] = None

    STATUSES = ("active", "past_due", "cancelled", "trialing", "unpaid")

    @classmethod
    def from_row(cls, row: sqlite3.Row) -> "Subscription":
        return cls(
            id=row["id"],
            tenant_id=row["tenant_id"],
            stripe_subscription_id=row["stripe_subscription_id"],
            status=row["status"],
            plan=row["plan"],
            current_period_start=datetime.fromisoformat(row["current_period_start"]),
            current_period_end=datetime.fromisoformat(row["current_period_end"]),
            created_at=datetime.fromisoformat(row["created_at"]),
            updated_at=datetime.fromisoformat(row["updated_at"]),
            cancelled_at=(
                datetime.fromisoformat(row["cancelled_at"])
                if row["cancelled_at"]
                else None
            ),
        )

    def is_active(self) -> bool:
        return self.status in ("active", "trialing")

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "tenant_id": self.tenant_id,
            "status": self.status,
            "plan": self.plan,
            "current_period_start": self.current_period_start.isoformat(),
            "current_period_end": self.current_period_end.isoformat(),
            "cancelled_at": self.cancelled_at.isoformat() if self.cancelled_at else None,
        }
