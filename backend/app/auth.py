from uuid import UUID

import jwt
from fastapi import Depends, Header

from .config import Settings, get_settings
from .errors import AppError
from .models import User


async def get_current_user(
    authorization: str | None = Header(default=None), settings: Settings = Depends(get_settings)
) -> User:
    if not authorization or not authorization.startswith("Bearer "):
        raise AppError(401, "Authentication is required.", "authentication_required")
    token = authorization.removeprefix("Bearer ").strip()
    if settings.demo_auth_enabled and token.startswith("demo-"):
        try:
            return User(id=UUID(token.removeprefix("demo-")), email="demo@example.com")
        except ValueError as exc:
            raise AppError(401, "Invalid demo token.", "invalid_token") from exc
    if not settings.supabase_jwt_secret:
        raise AppError(503, "Authentication is not configured on the server.", "auth_not_configured")
    try:
        payload = jwt.decode(token, settings.supabase_jwt_secret, algorithms=["HS256"], audience="authenticated")
        return User(id=UUID(str(payload["sub"])), email=payload.get("email"))
    except (jwt.PyJWTError, KeyError, ValueError) as exc:
        raise AppError(401, "Invalid or expired access token.", "invalid_token") from exc

