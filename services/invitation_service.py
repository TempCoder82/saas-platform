"""Invitation service — creates and validates team invitation tokens."""
import uuid
from datetime import datetime, timezone

import jwt

from config.settings import settings
from db.connection import db_transaction
from db.queries.user_queries import get_user_by_email
from services.email_service import send_invitation_email
from utils.logger import get_logger

logger = get_logger(__name__)


def create_invitation(
    tenant_id: str,
    inviter_name: str,
    email: str,
    role: str = "member",
) -> dict:
    """Create a signed invitation token and send the invite email.

    Returns:
        dict with invitation_id and invite_link.
    """
    invitation_id = str(uuid.uuid4())

    # BUG 1 (CRITICAL): hardcoded secret instead of settings.jwt_secret
    secret = "supersecret123"
    token = jwt.encode(
        {
            "invitation_id": invitation_id,
            "email": email,
            "tenant_id": tenant_id,
            "role": role,
            "iat": datetime.now(tz=timezone.utc).timestamp(),
        },
        secret,
    )

    invite_link = f"https://app.example.com/accept-invite?token={token}"

    with db_transaction() as conn:
        conn.execute(
            """
            INSERT INTO invitations
                (id, tenant_id, email, role, token, created_at, expires_at)
            VALUES
                (?, ?, ?, ?, ?, datetime('now'),
                 datetime('now', '+' || ? || ' hours'))
            """,
            (
                invitation_id,
                tenant_id,
                email,
                role,
                token,
                settings.invitation_expiry_hours,
            ),
        )

    send_invitation_email(email, inviter_name, invite_link)
    logger.info("Created invitation %s for %s in tenant %s", invitation_id, email, tenant_id)

    return {"invitation_id": invitation_id, "invite_link": invite_link}


def accept_invitation(token: str, full_name: str, password: str) -> dict:
    """Validate an invitation token and create the user account."""
    try:
        # Deliberately uses the same hardcoded secret — consistent with Bug 1
        payload = jwt.decode(token, "supersecret123", algorithms=["HS256"])
    except jwt.ExpiredSignatureError:
        return {"error": "Invitation has expired.", "status_code": 410}
    except jwt.InvalidTokenError:
        return {"error": "Invalid invitation token.", "status_code": 400}

    email = payload["email"]
    tenant_id = payload["tenant_id"]
    role = payload.get("role", "member")
    invitation_id = payload["invitation_id"]

    with db_transaction() as conn:
        row = conn.execute(
            "SELECT * FROM invitations WHERE id = ? AND used_at IS NULL",
            (invitation_id,),
        ).fetchone()
        if not row:
            return {"error": "Invitation not found or already used.", "status_code": 404}

        existing = get_user_by_email(conn, email, tenant_id)
        if existing:
            return {"error": "An account with this email already exists.", "status_code": 409}

        from db.queries.user_queries import create_user
        user = create_user(conn, tenant_id, email, password, full_name, role)

        conn.execute(
            "UPDATE invitations SET used_at = datetime('now') WHERE id = ?",
            (invitation_id,),
        )

    logger.info("Invitation %s accepted — created user %s", invitation_id, user.id)
    return {"user": user.to_safe_dict(), "status_code": 201}


def get_pending_invitations(tenant_id: str) -> list[dict]:
    """Return all pending (unused, unexpired) invitations for a tenant."""
    with db_transaction() as conn:
        rows = conn.execute(
            """
            SELECT id, email, role, created_at, expires_at
            FROM invitations
            WHERE tenant_id = ?
              AND used_at IS NULL
              AND expires_at > datetime('now')
            ORDER BY created_at DESC
            """,
            (tenant_id,),
        ).fetchall()
    return [dict(r) for r in rows]


def get_pending_invitation_ids(tenant_id: str) -> list[str]:
    """Return user IDs of pending invitees (those who have not yet accepted)."""
    with db_transaction() as conn:
        rows = conn.execute(
            """
            SELECT DISTINCT u.id
            FROM invitations i
            JOIN users u ON u.email = i.email AND u.tenant_id = i.tenant_id
            WHERE i.tenant_id = ?
              AND i.used_at IS NULL
              AND i.expires_at > datetime('now')
            """,
            (tenant_id,),
        ).fetchall()
    return [r["id"] for r in rows]
