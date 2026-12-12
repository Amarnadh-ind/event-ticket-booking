"""Password hashing and JWT access tokens."""

from datetime import datetime, timedelta, timezone

from jose import jwt
from passlib.context import CryptContext

from app.config import Settings

_password_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

# Verified against when the email is unknown, so a failed login costs the same
# bcrypt work either way and response timing doesn't reveal which emails exist.
_DUMMY_HASH = _password_context.hash("timing-equaliser-not-a-real-password")


def hash_password(plain_password: str) -> str:
    return _password_context.hash(plain_password)


def verify_password(plain_password: str, password_hash: str | None) -> bool:
    if password_hash is None:
        _password_context.verify(plain_password, _DUMMY_HASH)
        return False
    return _password_context.verify(plain_password, password_hash)


def create_access_token(settings: Settings, *, subject: str, role: str) -> str:
    now = datetime.now(timezone.utc)
    claims = {
        "sub": subject,
        "role": role,
        "iat": now,
        "exp": now + timedelta(minutes=settings.access_token_expire_minutes),
    }
    return jwt.encode(claims, settings.jwt_secret_key, algorithm=settings.jwt_algorithm)
