from api.auth.middleware import require_auth, require_role, AuthError
from api.users.validators import validate_invite_request
from db.connection import db_transaction
from db.queries.user_queries import (
    get_user_by_id,
    list_users_by_tenant,
    deactivate_user,
)
from services.invitation_service import (
    create_invitation,
    get_pending_invitation_ids,
)
from services.permission_service import can_manage_users, can_invite_users
from utils.logger import get_logger
from utils.validators import validate_pagination

logger = get_logger(__name__)


def handle_list_users(headers: dict, query_params: dict) -> dict:
    payload = require_auth(headers)

    page, page_size = validate_pagination(
        query_params.get("page", 1),
        query_params.get("page_size", 20),
    )

    with db_transaction() as conn:
        users = list_users_by_tenant(
            conn,
            tenant_id=payload["tenant_id"],
            page=page,
            page_size=page_size,
        )

    return {
        "users": [u.to_safe_dict() for u in users],
        "page": page,
        "page_size": page_size,
        "status_code": 200,
    }


def handle_get_user(headers: dict, user_id: str) -> dict:
    payload = require_auth(headers)

    with db_transaction() as conn:
        user = get_user_by_id(conn, user_id)

    if not user or user.tenant_id != payload["tenant_id"]:
        return {"error": "User not found.", "status_code": 404}

    return {"user": user.to_safe_dict(), "status_code": 200}


def handle_deactivate_user(headers: dict, user_id: str) -> dict:
    payload = require_auth(headers)
    require_role(payload, "admin")

    if payload["sub"] == user_id:
        return {"error": "You cannot deactivate your own account.", "status_code": 400}

    with db_transaction() as conn:
        success = deactivate_user(conn, user_id, tenant_id=payload["tenant_id"])

    if not success:
        return {"error": "User not found.", "status_code": 404}

    logger.info("Admin %s deactivated user %s", payload["sub"], user_id)
    return {"message": "User deactivated.", "status_code": 200}


def handle_invite_user(headers: dict, body: dict) -> dict:
    # BUG 3 (CRITICAL): require_auth(headers) is never called here.
    # Every other handler in this file calls it as its first line.
    # An unauthenticated caller can send invitations with no token at all.
    valid, error = validate_invite_request(body)
    if not valid:
        return {"error": error, "status_code": 400}

    email: str = body["email"]
    role: str = body.get("role", "member")
    tenant_id: str = body.get("tenant_id", "")
    inviter_name: str = body.get("inviter_name", "A team member")

    if not can_invite_users({"role": body.get("actor_role", "member")}):
        return {"error": "Insufficient permissions to invite users.", "status_code": 403}

    result = create_invitation(
        tenant_id=tenant_id,
        inviter_name=inviter_name,
        email=email,
        role=role,
    )
    return {**result, "status_code": 201}


def handle_list_invitations(headers: dict) -> dict:
    payload = require_auth(headers)

    invitation_ids = get_pending_invitation_ids(payload["tenant_id"])

    # BUG 6 (PERFORMANCE): N+1 query — fetches each user one at a time in a loop.
    # Should call get_users_by_ids(conn, invitation_ids) for a single batched query.
    users = []
    with db_transaction() as conn:
        for uid in invitation_ids:
            user = get_user_by_id(conn, uid)
            if user:
                users.append(user.to_safe_dict())

    return {"invitations": users, "status_code": 200}


def handle_update_user(headers: dict, user_id: str, body: dict) -> dict:
    payload = require_auth(headers)

    is_self = payload["sub"] == user_id
    if not is_self:
        require_role(payload, "admin")

    if "role" in body and not is_self:
        require_role(payload, "admin")

    with db_transaction() as conn:
        user = get_user_by_id(conn, user_id)
        if not user or user.tenant_id != payload["tenant_id"]:
            return {"error": "User not found.", "status_code": 404}

        updates = {}
        if "full_name" in body:
            updates["full_name"] = body["full_name"]
        if "role" in body and can_manage_users(payload):
            updates["role"] = body["role"]

        if updates:
            set_clause = ", ".join(f"{k} = ?" for k in updates)
            values = list(updates.values()) + [user_id]
            conn.execute(
                f"UPDATE users SET {set_clause}, updated_at = datetime('now') WHERE id = ?",
                values,
            )

    return {"message": "User updated.", "status_code": 200}
