from utils.validators import is_valid_email, is_non_empty_string


def validate_invite_request(body: dict) -> tuple[bool, str]:
    email = body.get("email", "")
    if not is_valid_email(email):
        return False, "A valid email address is required."

    role = body.get("role", "member")
    if role not in ("member", "admin"):
        return False, "role must be 'member' or 'admin'."

    return True, ""


def validate_update_user_request(body: dict) -> tuple[bool, str]:
    if "full_name" in body and not is_non_empty_string(body["full_name"], max_length=120):
        return False, "full_name must be a non-empty string (max 120 characters)."

    if "role" in body and body["role"] not in ("member", "admin"):
        return False, "role must be 'member' or 'admin'."

    return True, ""
