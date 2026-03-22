from db.models.user import User
from utils.security import verify_password, encode_jwt
from utils.logger import get_logger

logger = get_logger(__name__)


def authenticate_user(user: User, plain_password: str) -> bool:
    return verify_password(plain_password, user.password_hash)


def build_auth_response(user: User, status_code: int = 200) -> dict:
    token = encode_jwt({
        "sub": user.id,
        "tenant_id": user.tenant_id,
        "email": user.email,
        "role": user.role,
    })
    return {
        "token": token,
        "user": user.to_safe_dict(),
        "status_code": status_code,
    }


def build_jwt_payload(user: User) -> dict:
    return {
        "sub": user.id,
        "tenant_id": user.tenant_id,
        "email": user.email,
        "role": user.role,
    }
