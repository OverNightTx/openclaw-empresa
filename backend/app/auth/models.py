"""
Auth data models - dataclasses following project patterns.
"""

from dataclasses import dataclass, field
from enum import Enum
from typing import List, Optional
from datetime import datetime


class UserRole(str, Enum):
    ADMIN = "admin"
    AUDITOR = "auditor"
    VIEWER = "viewer"


@dataclass
class User:
    user_id: str
    username: str
    email: str
    hashed_password: str
    roles: List[UserRole] = field(default_factory=list)
    is_active: bool = True
    created_at: str = field(default_factory=lambda: datetime.utcnow().isoformat())

    def to_dict(self) -> dict:
        return {
            "user_id": self.user_id,
            "username": self.username,
            "email": self.email,
            "roles": [r.value for r in self.roles],
            "is_active": self.is_active,
            "created_at": self.created_at,
        }


@dataclass
class TokenPayload:
    sub: str  # user_id
    username: str
    roles: List[str]
    exp: Optional[float] = None
    type: str = "access"  # "access" or "refresh"


@dataclass
class TokenResponse:
    access_token: str
    refresh_token: str
    token_type: str = "bearer"

    def to_dict(self) -> dict:
        return {
            "access_token": self.access_token,
            "refresh_token": self.refresh_token,
            "token_type": self.token_type,
        }
