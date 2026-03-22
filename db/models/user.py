from __future__ import annotations

import sqlite3
from dataclasses import dataclass
from datetime import datetime
from typing import Optional


@dataclass
class User:
    id: str
    tenant_id: str
    email: str
    password_hash: str
    role: str
    full_name: str
    is_active: bool
    created_at: datetime
    updated_at: datetime
    last_login_at: Optional[datetime] = None

    ROLES = ("member", "admin", "owner")

    @classmethod
    def from_row(cls, row: sqlite3.Row) -> "User":
        return cls(
            id=row["id"],
            tenant_id=row["tenant_id"],
            email=row["email"],
            password_hash=row["password_hash"],
            role=row["role"],
            full_name=row["full_name"],
            is_active=bool(row["is_active"]),
            created_at=_parse_dt(row["created_at"]),
            updated_at=_parse_dt(row["updated_at"]),
            last_login_at=_parse_dt(row["last_login_at"]) if row["last_login_at"] else None,
        )

    def to_safe_dict(self) -> dict:
        return {
            "id": self.id,
            "tenant_id": self.tenant_id,
            "email": self.email,
            "role": self.role,
            "full_name": self.full_name,
            "is_active": self.is_active,
            "created_at": self.created_at.isoformat(),
            "last_login_at": self.last_login_at.isoformat() if self.last_login_at else None,
        }

    def is_admin_or_above(self) -> bool:
        hierarchy = {r: i for i, r in enumerate(self.ROLES)}
        return hierarchy.get(self.role, -1) >= hierarchy["admin"]


def _parse_dt(value: str) -> datetime:
    return datetime.fromisoformat(value)
