from datetime import datetime, timedelta, timezone
from hmac import compare_digest

import jwt
from fastapi import HTTPException, status

from apps.api.settings import Settings


class AuthError(RuntimeError):
    """Raised when authentication configuration or credentials are invalid."""


def issue_token(email: str, password: str, settings: Settings) -> str:
    if not settings.auth_email or not settings.auth_password:
        raise AuthError("Authentication is not configured")
    if not compare_digest(email, settings.auth_email) or not compare_digest(password, settings.auth_password):
        raise AuthError("Invalid email or password")
    now = datetime.now(timezone.utc)
    payload = {
        "sub": email,
        "iat": now,
        "exp": now + timedelta(minutes=settings.jwt_expire_minutes),
    }
    return jwt.encode(payload, settings.jwt_secret, algorithm="HS256")


def current_user(token: str, settings: Settings) -> str:
    try:
        payload = jwt.decode(token, settings.jwt_secret, algorithms=["HS256"])
        email = payload.get("sub")
        if not isinstance(email, str) or not email:
            raise AuthError("Invalid token subject")
        return email
    except (jwt.InvalidTokenError, AuthError) as exc:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid or expired token") from exc
