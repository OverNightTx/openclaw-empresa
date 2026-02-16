"""
Auth module - JWT authentication for Openclaw Empresa API.
"""

from .models import User, UserRole, TokenPayload, TokenResponse
from .password import hash_password, verify_password
from .jwt import create_access_token, create_refresh_token, verify_token
from .dependencies import get_current_user, require_roles
from .in_memory_store import UserStore, USER_STORE

__all__ = [
    "User",
    "UserRole",
    "TokenPayload",
    "TokenResponse",
    "hash_password",
    "verify_password",
    "create_access_token",
    "create_refresh_token",
    "verify_token",
    "get_current_user",
    "require_roles",
    "UserStore",
    "USER_STORE",
]
