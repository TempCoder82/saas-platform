from __future__ import annotations

import sqlite3
from dataclasses import dataclass
from datetime import datetime
from typing import Optional


@dataclass
class Tenant:
    id: str
    name: str
    slug: str
    plan: str
    is_active: bool
    created_at: datetime
    updated_at: datetime
    billing_email: Optional[str] = None
    stripe_customer_id: Optional[str] = None

    PLANS = ("free", "starter", "pro", "enterprise")

    @classmethod
    def from_row(cls, row: sqlite3.Row) -> "Tenant":
        return cls(
            id=row["id"],
            name=row["name"],
            slug=row["slug"],
            plan=row["plan"],
            is_active=bool(row["is_active"]),
            created_at=datetime.fromisoformat(row["created_at"]),
            updated_at=datetime.fromisoformat(row["updated_at"]),
            billing_email=row["billing_email"],
            stripe_customer_id=row["stripe_customer_id"],
        )

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "name": self.name,
            "slug": self.slug,
            "plan": self.plan,
            "is_active": self.is_active,
            "billing_email": self.billing_email,
            "created_at": self.created_at.isoformat(),
        }
