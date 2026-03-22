import re
from typing import Any

EMAIL_RE = re.compile(r"^[a-zA-Z0-9._%+\-]+@[a-zA-Z0-9.\-]+\.[a-zA-Z]{2,}$")
UUID_RE = re.compile(
    r"^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$",
    re.IGNORECASE,
)


def is_valid_email(value: Any) -> bool:
    if not isinstance(value, str):
        return False
    return bool(EMAIL_RE.match(value.strip()))


def is_valid_uuid(value: Any) -> bool:
    if not isinstance(value, str):
        return False
    return bool(UUID_RE.match(value.strip()))


def is_strong_password(password: Any) -> tuple[bool, str]:
    if not isinstance(password, str):
        return False, "Password must be a string."
    if len(password) < 10:
        return False, "Password must be at least 10 characters."
    if not re.search(r"[A-Z]", password):
        return False, "Password must contain at least one uppercase letter."
    if not re.search(r"[a-z]", password):
        return False, "Password must contain at least one lowercase letter."
    if not re.search(r"\d", password):
        return False, "Password must contain at least one digit."
    if not re.search(r"[^a-zA-Z0-9]", password):
        return False, "Password must contain at least one special character."
    return True, ""


def is_non_empty_string(value: Any, max_length: int = 255) -> bool:
    return isinstance(value, str) and 0 < len(value.strip()) <= max_length


def validate_pagination(page: Any, page_size: Any) -> tuple[int, int]:
    try:
        p = max(1, int(page))
    except (TypeError, ValueError):
        p = 1
    try:
        ps = min(100, max(1, int(page_size)))
    except (TypeError, ValueError):
        ps = 20
    return p, ps
