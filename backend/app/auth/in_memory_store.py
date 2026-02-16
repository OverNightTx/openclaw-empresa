"""
In-memory user store with 3 default users for development.
"""

from typing import Dict, Optional

from .models import User, UserRole
from .password import hash_password


class UserStore:
    """Temporary in-memory user store."""

    def __init__(self):
        self.users: Dict[str, User] = {}
        self._by_username: Dict[str, str] = {}  # username -> user_id

    def add(self, user: User):
        self.users[user.user_id] = user
        self._by_username[user.username] = user.user_id

    def get_by_id(self, user_id: str) -> Optional[User]:
        return self.users.get(user_id)

    def get_by_username(self, username: str) -> Optional[User]:
        uid = self._by_username.get(username)
        return self.users.get(uid) if uid else None


def _create_default_store() -> UserStore:
    store = UserStore()

    store.add(User(
        user_id="usr-admin-001",
        username="admin",
        email="admin@openclaw.com",
        hashed_password=hash_password("admin123"),
        roles=[UserRole.ADMIN, UserRole.AUDITOR, UserRole.VIEWER],
    ))

    store.add(User(
        user_id="usr-auditor-001",
        username="auditor",
        email="auditor@openclaw.com",
        hashed_password=hash_password("auditor123"),
        roles=[UserRole.AUDITOR, UserRole.VIEWER],
    ))

    store.add(User(
        user_id="usr-viewer-001",
        username="viewer",
        email="viewer@openclaw.com",
        hashed_password=hash_password("viewer123"),
        roles=[UserRole.VIEWER],
    ))

    return store


USER_STORE = _create_default_store()
