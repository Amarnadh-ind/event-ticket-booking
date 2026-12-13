"""Authentication and authorisation dependencies for protected routes."""

from typing import Annotated

from fastapi import Depends
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from jose import JWTError, jwt

from app.dependencies import AppSettings, DbSession
from app.errors import ForbiddenError, UnauthorizedError
from app.models.user import User, UserRole

# auto_error=False so a missing header goes through our handler and keeps the
# {"error": ...} shape instead of FastAPI's default 403 body.
_bearer_scheme = HTTPBearer(auto_error=False)


def get_current_user(
    db: DbSession,
    settings: AppSettings,
    credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(_bearer_scheme)],
) -> User:
    if credentials is None:
        raise UnauthorizedError("Authentication required")
    try:
        claims = jwt.decode(
            credentials.credentials, settings.jwt_secret_key, algorithms=[settings.jwt_algorithm]
        )
        user_id = int(claims["sub"])
    except (JWTError, KeyError, ValueError) as exc:
        raise UnauthorizedError("Invalid or expired token") from exc

    user = db.get(User, user_id)
    if user is None:
        # Token outlived its account; treat exactly like a bad token.
        raise UnauthorizedError("Invalid or expired token")
    return user


CurrentUser = Annotated[User, Depends(get_current_user)]


def require_admin(user: CurrentUser) -> User:
    # The role is read from the database on every request rather than from the
    # token, so a demoted admin loses access immediately.
    if user.role is not UserRole.ADMIN:
        raise ForbiddenError("Admin privileges required")
    return user


AdminUser = Annotated[User, Depends(require_admin)]
