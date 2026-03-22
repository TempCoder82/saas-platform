"""Authentication and authorisation middleware.

Every protected route must call ``require_auth(headers)`` as its first
statement. The returned payload dict contains at minimum:
  - ``sub``       — the user's UUID
  - ``tenant_id`` — the tenant the user belongs to
  - ``role``      — the user's role (member | admin | owner)
  - ``email``     — the user's email address

``require_role`` enforces the role hierarchy:
  member (0) < admin (1) < owner (2)
"""
from __future__ import annotations

import jwt

from utils.logger import get_logger
from utils.security import decode_jwt

logger = get_logger(__name__)

_ROLE_HIERARCHY: dict[str, int] = {
    "member": 0,
    "admin": 1,
    "owner": 2,
}


class AuthError(Exception):
    def __init__(self, message: str, status_code: int = 401) -> None:
        super().__init__(message)
        self.status_code = status_code


def require_auth(headers: dict) -> dict:
    """Extract and validate the Bearer JWT from request headers.

    Returns:
        The decoded JWT payload dict.

    Raises:
        AuthError: If the token is missing, malformed, expired, or invalid.
    """
    auth_header: str | None = headers.get("Authorization") or headers.get("authorization")

    if not auth_header:
        raise AuthError("Missing Authorization header.")

    parts = auth_header.split()
    if len(parts) != 2 or parts[0].lower() != "bearer":
        raise AuthError("Authorization header must be 'Bearer <token>'.")

    token = parts[1]

    try:
        payload = decode_jwt(token)
    except jwt.ExpiredSignatureError:
        raise AuthError("Token has expired.")
    except jwt.InvalidTokenError as exc:
        logger.debug("Invalid JWT: %s", exc)
        raise AuthError("Invalid token.")

    _validate_payload(payload)
    return payload


def require_role(payload: dict, required_role: str) -> None:
    """Assert that the authenticated user has at least ``required_role``.

    Raises:
        AuthError: With status_code 403 if the user's role is insufficient.
    """
    if required_role not in _ROLE_HIERARCHY:
        raise ValueError(f"Unknown role: {required_role!r}")

    user_role = payload.get("role", "")
    user_level = _ROLE_HIERARCHY.get(user_role, -1)
    required_level = _ROLE_HIERARCHY[required_role]

    if user_level < required_level:
        raise AuthError(
            f"Requires role '{required_role}', but user has role '{user_role}'.",
            status_code=403,
        )


def _validate_payload(payload: dict) -> None:
    required_fields = ("sub", "tenant_id", "role", "email")
    missing = [f for f in required_fields if f not in payload]
    if missing:
        raise AuthError(f"Token payload missing fields: {missing}")
