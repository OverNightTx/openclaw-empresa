"""
JWT token creation and verification using python-jose.
"""

import os
from datetime import datetime, timedelta, timezone
from typing import Optional

from jose import jwt, JWTError

from .models import TokenPayload

SECRET_KEY = os.getenv("JWT_SECRET_KEY", "openclaw-dev-secret-change-in-production")
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 30
REFRESH_TOKEN_EXPIRE_MINUTES = 60 * 24 * 7  # 7 days


def create_access_token(payload: TokenPayload) -> str:
    expire = datetime.now(timezone.utc) + timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
    data = {
        "sub": payload.sub,
        "username": payload.username,
        "roles": payload.roles,
        "type": "access",
        "exp": expire,
    }
    return jwt.encode(data, SECRET_KEY, algorithm=ALGORITHM)


def create_refresh_token(payload: TokenPayload) -> str:
    expire = datetime.now(timezone.utc) + timedelta(minutes=REFRESH_TOKEN_EXPIRE_MINUTES)
    data = {
        "sub": payload.sub,
        "username": payload.username,
        "roles": payload.roles,
        "type": "refresh",
        "exp": expire,
    }
    return jwt.encode(data, SECRET_KEY, algorithm=ALGORITHM)


def verify_token(token: str, expected_type: str = "access") -> Optional[TokenPayload]:
    """Verify and decode a JWT token. Returns None if invalid."""
    try:
        data = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        if data.get("type") != expected_type:
            return None
        return TokenPayload(
            sub=data["sub"],
            username=data["username"],
            roles=data["roles"],
            exp=data.get("exp"),
            type=data["type"],
        )
    except JWTError:
        return None
