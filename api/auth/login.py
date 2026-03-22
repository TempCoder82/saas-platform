from db.connection import db_transaction
from db.queries.user_queries import get_user_by_email, update_user_last_login
from services.auth_service import authenticate_user, build_auth_response
from utils.logger import get_logger
from utils.validators import is_valid_email

logger = get_logger(__name__)


def handle_login(body: dict) -> dict:
    email: str = body.get("email", "").strip().lower()
    password: str = body.get("password", "")
    tenant_id: str = body.get("tenant_id", "").strip()

    if not email or not is_valid_email(email):
        return {"error": "Invalid email address.", "status_code": 400}
    if not password:
        return {"error": "Password is required.", "status_code": 400}
    if not tenant_id:
        return {"error": "tenant_id is required.", "status_code": 400}

    with db_transaction() as conn:
        user = get_user_by_email(conn, email, tenant_id)

        if not user:
            logger.info("Login failed — unknown email %s in tenant %s", email, tenant_id)
            return {"error": "Invalid credentials.", "status_code": 401}

        if not user.is_active:
            return {"error": "Account is deactivated.", "status_code": 403}

        authenticated = authenticate_user(user, password)
        if not authenticated:
            logger.info("Login failed — wrong password for %s", email)
            return {"error": "Invalid credentials.", "status_code": 401}

        update_user_last_login(conn, user.id)

    logger.info("User %s logged in successfully", user.id)
    return build_auth_response(user)
