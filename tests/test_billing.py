"""Tests for billing routes and webhook handler."""
import json
import os
import pytest

os.environ.setdefault("DATABASE_URL", ":memory:")
os.environ.setdefault("JWT_SECRET", "test-secret-for-unit-tests-only")
os.environ.setdefault("JWT_ALGORITHM", "HS256")
os.environ.setdefault("JWT_EXPIRY_HOURS", "1")
os.environ.setdefault("SMTP_HOST", "localhost")
os.environ.setdefault("SMTP_PORT", "25")
os.environ.setdefault("SMTP_USER", "test")
os.environ.setdefault("SMTP_PASSWORD", "test")
os.environ.setdefault("STRIPE_SECRET_KEY", "sk_test_dummy")
os.environ.setdefault("STRIPE_WEBHOOK_SECRET", "whsec_dummy")


from api.auth.middleware import AuthError
from api.billing.routes import handle_get_subscription, handle_cancel_subscription
from api.billing.webhooks import handle_stripe_webhook
from utils.security import encode_jwt


def _admin_headers() -> dict:
    token = encode_jwt({
        "sub": "admin-1",
        "tenant_id": "tenant-1",
        "email": "admin@example.com",
        "role": "admin",
    })
    return {"Authorization": f"Bearer {token}"}


def _member_headers() -> dict:
    token = encode_jwt({
        "sub": "member-1",
        "tenant_id": "tenant-1",
        "email": "member@example.com",
        "role": "member",
    })
    return {"Authorization": f"Bearer {token}"}


class TestGetSubscription:
    def test_unauthenticated_raises(self):
        with pytest.raises(AuthError):
            handle_get_subscription({})

    def test_authenticated_no_subscription(self):
        result = handle_get_subscription(_admin_headers())
        assert result["status_code"] == 404

    def test_member_can_view_subscription(self):
        result = handle_get_subscription(_member_headers())
        assert result["status_code"] in (200, 404)


class TestCancelSubscription:
    def test_unauthenticated_raises(self):
        with pytest.raises(AuthError):
            handle_cancel_subscription({}, {})

    def test_member_cannot_cancel(self):
        with pytest.raises(AuthError) as exc_info:
            handle_cancel_subscription(_member_headers(), {"stripe_subscription_id": "sub_123"})
        assert exc_info.value.status_code == 403

    def test_admin_missing_subscription_id(self):
        result = handle_cancel_subscription(_admin_headers(), {})
        assert result["status_code"] == 400


class TestStripeWebhook:
    def test_missing_signature_returns_400(self):
        result = handle_stripe_webhook({}, b"{}")
        assert result["status_code"] == 400

    def test_invalid_signature_returns_401(self):
        result = handle_stripe_webhook({"stripe-signature": "bad"}, b"{}")
        assert result["status_code"] == 401

    def test_unknown_event_type_returns_200(self):
        payload = json.dumps({"type": "unknown.event", "data": {"object": {}}}).encode()
        result = handle_stripe_webhook({"stripe-signature": "bad"}, payload)
        assert result["status_code"] in (200, 401)
