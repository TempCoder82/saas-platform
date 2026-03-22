from db.connection import db_transaction
from db.queries.user_queries import get_user_by_email, create_user
from services.auth_service import build_auth_response
from utils.logger import get_logger
from utils.validators import is_valid_email, is_strong_password, is_non_empty_string

logger = get_logger(__name__)


def handle_register(body: dict) -> dict:
    email: str = body.get("email", "").strip().lower()
    password: str = body.get("password", "")
    full_name: str = body.get("full_name", "").strip()
    tenant_id: str = body.get("tenant_id", "").strip()

    if not email or not is_valid_email(email):
        return {"error": "Invalid email address.", "status_code": 400}

    ok, msg = is_strong_password(password)
    if not ok:
        return {"error": msg, "status_code": 400}

    if not is_non_empty_string(full_name, max_length=120):
        return {"error": "full_name is required (max 120 characters).", "status_code": 400}

    if not is_non_empty_string(tenant_id):
        return {"error": "tenant_id is required.", "status_code": 400}

    with db_transaction() as conn:
        existing = get_user_by_email(conn, email, tenant_id)
        if existing:
            return {"error": "An account with that email already exists.", "status_code": 409}

        user = create_user(
            conn,
            tenant_id=tenant_id,
            email=email,
            password=password,
            full_name=full_name,
            role="member",
        )

    logger.info("Registered new user %s in tenant %s", user.id, tenant_id)
    return build_auth_response(user, status_code=201)
