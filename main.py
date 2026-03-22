"""Application entrypoint.

This module wires up the route handlers and exposes a ``dispatch``
function that maps (method, path) → handler. In production you would
wrap this with an ASGI or WSGI adapter (e.g. FastAPI, Flask).

For now it serves as a clear, importable routing table that makes the
full handler inventory visible at a glance.
"""
from __future__ import annotations

import json
from typing import Any, Callable

from api.auth.login import handle_login
from api.auth.register import handle_register
from api.auth.middleware import AuthError
from api.users.routes import (
    handle_list_users,
    handle_get_user,
    handle_deactivate_user,
    handle_update_user,
)
from api.billing.routes import (
    handle_get_subscription,
    handle_cancel_subscription,
    handle_billing_portal,
)
from api.billing.webhooks import handle_stripe_webhook
from utils.logger import get_logger

logger = get_logger(__name__)

# ---------------------------------------------------------------------------
# Route table
# ---------------------------------------------------------------------------

ROUTES: dict[tuple[str, str], Callable] = {
    ("POST", "/auth/login"):             handle_login,
    ("POST", "/auth/register"):          handle_register,
    ("GET",  "/users"):                  handle_list_users,
    ("GET",  "/users/{user_id}"):        handle_get_user,
    ("PATCH",  "/users/{user_id}"):      handle_update_user,
    ("DELETE", "/users/{user_id}"):      handle_deactivate_user,
    ("GET",  "/billing/subscription"):   handle_get_subscription,
    ("POST", "/billing/cancel"):         handle_cancel_subscription,
    ("GET",  "/billing/portal"):         handle_billing_portal,
    ("POST", "/billing/webhook"):        handle_stripe_webhook,
}


def dispatch(
    method: str,
    path: str,
    headers: dict,
    body: dict | None = None,
    query_params: dict | None = None,
    path_params: dict | None = None,
    raw_body: bytes | None = None,
) -> dict:
    handler = ROUTES.get((method.upper(), path))
    if handler is None:
        return {"error": "Not found.", "status_code": 404}

    try:
        kwargs: dict[str, Any] = {}
        if body is not None:
            kwargs["body"] = body
        if query_params is not None:
            kwargs["query_params"] = query_params
        if path_params:
            kwargs.update(path_params)
        if raw_body is not None:
            kwargs["raw_body"] = raw_body

        return handler(headers, **kwargs)

    except AuthError as exc:
        logger.info("AuthError on %s %s: %s", method, path, exc)
        return {"error": str(exc), "status_code": exc.status_code}

    except Exception as exc:
        logger.error("Unhandled error on %s %s: %s", method, path, exc, exc_info=True)
        return {"error": "Internal server error.", "status_code": 500}


if __name__ == "__main__":
    import sys

    print(f"Registered routes ({len(ROUTES)}):")
    for (method, path) in ROUTES:
        print(f"  {method:6s}  {path}")
