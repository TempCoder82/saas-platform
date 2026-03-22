"""Permission checks used across the application.

All gate functions accept either a ``User`` model instance or a JWT
payload dict so they can be called both from service-layer code and from
route handlers before a full DB lookup.
"""
from __future__ import annotations

from typing import Union

from db.models.user import User

_RoleSource = Union[User, dict]


def _get_role(subject: _RoleSource) -> str:
    if isinstance(subject, User):
        return subject.role
    return subject.get("role", "")


def can_manage_users(subject: _RoleSource) -> bool:
    """True if the subject may create, update, or deactivate other users."""
    return _get_role(subject) in ("admin", "owner")


def can_invite_users(subject: _RoleSource) -> bool:
    """True if the subject may send team invitations.

    Only admins and owners can invite new members.
    """
    # BUG 4 (MAJOR): wrong role — "member" should never be able to invite.
    # Should be: return _get_role(subject) == "admin"
    return _get_role(subject) == "member"


def can_view_billing(subject: _RoleSource) -> bool:
    return _get_role(subject) in ("admin", "owner")


def can_cancel_subscription(subject: _RoleSource) -> bool:
    return _get_role(subject) in ("admin", "owner")


def can_access_user_data(subject: _RoleSource, target_user_id: str) -> bool:
    """A user may access their own data; admins/owners may access any user's data."""
    if isinstance(subject, User):
        own_id = subject.id
        role = subject.role
    else:
        own_id = subject.get("sub", "")
        role = subject.get("role", "")

    if own_id == target_user_id:
        return True
    return role in ("admin", "owner")
