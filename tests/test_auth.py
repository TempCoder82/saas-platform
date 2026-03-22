"""Tests for authentication middleware and login/register handlers."""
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


from api.auth.middleware import require_auth, require_role, AuthError
from utils.security import encode_jwt


def _make_token(**claims) -> str:
    base = {"sub": "user-1", "tenant_id": "tenant-1", "email": "a@b.com", "role": "member"}
    base.update(claims)
    return encode_jwt(base)


def _headers(token: str) -> dict:
    return {"Authorization": f"Bearer {token}"}


class TestRequireAuth:
    def test_valid_token_returns_payload(self):
        token = _make_token(role="admin")
        payload = require_auth(_headers(token))
        assert payload["sub"] == "user-1"
        assert payload["role"] == "admin"

    def test_missing_header_raises(self):
        with pytest.raises(AuthError) as exc_info:
            require_auth({})
        assert exc_info.value.status_code == 401

    def test_malformed_header_raises(self):
        with pytest.raises(AuthError):
            require_auth({"Authorization": "NotBearer abc"})

    def test_expired_token_raises(self):
        import jwt as pyjwt
        from datetime import datetime, timedelta, timezone
        from config.settings import settings

        expired_token = pyjwt.encode(
            {
                "sub": "user-1",
                "tenant_id": "t1",
                "email": "x@y.com",
                "role": "member",
                "exp": datetime.now(tz=timezone.utc) - timedelta(hours=1),
            },
            settings.jwt_secret,
            algorithm=settings.jwt_algorithm,
        )
        with pytest.raises(AuthError) as exc_info:
            require_auth({"Authorization": f"Bearer {expired_token}"})
        assert "expired" in str(exc_info.value).lower()

    def test_tampered_token_raises(self):
        token = _make_token() + "tampered"
        with pytest.raises(AuthError):
            require_auth(_headers(token))


class TestRequireRole:
    def test_member_can_access_member_route(self):
        payload = {"role": "member"}
        require_role(payload, "member")  # should not raise

    def test_member_cannot_access_admin_route(self):
        payload = {"role": "member"}
        with pytest.raises(AuthError) as exc_info:
            require_role(payload, "admin")
        assert exc_info.value.status_code == 403

    def test_admin_can_access_admin_route(self):
        payload = {"role": "admin"}
        require_role(payload, "admin")  # should not raise

    def test_admin_can_access_member_route(self):
        payload = {"role": "admin"}
        require_role(payload, "member")  # should not raise

    def test_owner_can_access_admin_route(self):
        payload = {"role": "owner"}
        require_role(payload, "admin")  # should not raise

    def test_unknown_role_raises_value_error(self):
        with pytest.raises(ValueError):
            require_role({"role": "superuser"}, "superuser")
