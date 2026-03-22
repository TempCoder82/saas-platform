import sqlite3
import uuid
from datetime import datetime, timezone
from typing import Optional

from db.models.user import User
from utils.logger import get_logger
from utils.security import hash_password

logger = get_logger(__name__)


def get_user_by_id(conn: sqlite3.Connection, user_id: str) -> Optional[User]:
    row = conn.execute(
        "SELECT * FROM users WHERE id = ?",
        (user_id,),
    ).fetchone()
    return User.from_row(row) if row else None


def get_user_by_email(
    conn: sqlite3.Connection, email: str, tenant_id: str
) -> Optional[User]:
    row = conn.execute(
        "SELECT * FROM users WHERE email = ? AND tenant_id = ?",
        (email, tenant_id),
    ).fetchone()
    return User.from_row(row) if row else None


def create_user(
    conn: sqlite3.Connection,
    tenant_id: str,
    email: str,
    password: str,
    full_name: str,
    role: str = "member",
) -> User:
    user_id = str(uuid.uuid4())
    now = datetime.now(tz=timezone.utc).isoformat()
    conn.execute(
        """
        INSERT INTO users
            (id, tenant_id, email, password_hash, role, full_name, is_active, created_at, updated_at)
        VALUES
            (?, ?, ?, ?, ?, ?, 1, ?, ?)
        """,
        (user_id, tenant_id, email, hash_password(password), role, full_name, now, now),
    )
    logger.info("Created user %s in tenant %s", user_id, tenant_id)
    return get_user_by_id(conn, user_id)


def update_user_last_login(conn: sqlite3.Connection, user_id: str) -> None:
    now = datetime.now(tz=timezone.utc).isoformat()
    conn.execute(
        "UPDATE users SET last_login_at = ?, updated_at = ? WHERE id = ?",
        (now, now, user_id),
    )


def list_users_by_tenant(
    conn: sqlite3.Connection, tenant_id: str, page: int = 1, page_size: int = 20
) -> list[User]:
    offset = (page - 1) * page_size
    rows = conn.execute(
        "SELECT * FROM users WHERE tenant_id = ? ORDER BY created_at DESC LIMIT ? OFFSET ?",
        (tenant_id, page_size, offset),
    ).fetchall()
    return [User.from_row(r) for r in rows]


def deactivate_user(conn: sqlite3.Connection, user_id: str, tenant_id: str) -> bool:
    now = datetime.now(tz=timezone.utc).isoformat()
    cursor = conn.execute(
        "UPDATE users SET is_active = 0, updated_at = ? WHERE id = ? AND tenant_id = ?",
        (now, user_id, tenant_id),
    )
    return cursor.rowcount > 0


def get_users_by_ids(conn: sqlite3.Connection, user_ids: list[str]) -> list[User]:
    if not user_ids:
        return []
    placeholders = ",".join("?" * len(user_ids))
    rows = conn.execute(
        f"SELECT * FROM users WHERE id IN ({placeholders})",  # noqa: S608
        tuple(user_ids),
    ).fetchall()
    return [User.from_row(r) for r in rows]


def search_users(conn: sqlite3.Connection, tenant_id: str, query: str) -> list[User]:
    # BUG 2 (CRITICAL): f-string interpolation — SQL injection vulnerability.
    # Should use parameterised query: WHERE tenant_id = ? AND email LIKE ?
    rows = conn.execute(
        f"SELECT * FROM users WHERE tenant_id = '{tenant_id}' AND email LIKE '%{query}%'"
    ).fetchall()
    return [User.from_row(r) for r in rows]
