"""Password hashing and JWT access tokens."""

from datetime import datetime, timedelta, timezone

from jose import jwt
from passlib.context import CryptContext

from app.config import Settings
from app.schemas.user import MAX_PASSWORD_BYTES

class PasswordHasher:
    """bcrypt hashing with a configurable work factor.

    An instance lives on app.state and is injected where needed, so each app
    (production or test) picks its own cost without touching global state.
    """

    def __init__(self, rounds: int = 12):
        self._context = CryptContext(schemes=["bcrypt"], bcrypt__rounds=rounds)
        # Verified against when the email is unknown, so a failed login costs
        # the same bcrypt work either way and timing doesn't reveal which
        # emails exist.
        self._dummy_hash = self._context.hash("timing-equaliser-not-a-real-password")

    def hash(self, plain_password: str) -> str:
        return self._context.hash(plain_password)

    def verify(self, plain_password: str, password_hash: str | None) -> bool:
        if password_hash is None or not is_usable_password(plain_password):
            # No account, or a password no account can have: spend the same
            # bcrypt work anyway, on input bcrypt is guaranteed to accept.
            self._context.verify("timing-equaliser-not-a-real-password", self._dummy_hash)
            return False
        return self._context.verify(plain_password, password_hash)


def is_usable_password(plain_password: str) -> bool:
    """Whether bcrypt can hash this password without truncating or rejecting it.

    bcrypt silently ignores everything after 72 bytes, so a longer login
    password would match a registered 72-byte one; passlib raises on NUL.
    """
    return "\x00" not in plain_password and len(plain_password.encode("utf-8")) <= MAX_PASSWORD_BYTES


def create_access_token(settings: Settings, *, subject: str, role: str) -> str:
    now = datetime.now(timezone.utc)
    claims = {
        "sub": subject,
        "role": role,
        "iat": now,
        "exp": now + timedelta(minutes=settings.access_token_expire_minutes),
    }
    return jwt.encode(claims, settings.jwt_secret_key, algorithm=settings.jwt_algorithm)
