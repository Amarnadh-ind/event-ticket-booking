from datetime import datetime

from email_validator import EmailNotValidError, validate_email
from pydantic import BaseModel, ConfigDict, field_validator

from app.models.user import UserRole

MIN_PASSWORD_LENGTH = 8
MAX_NAME_LENGTH = 100
# bcrypt only reads the first 72 bytes; anything longer would be silently
# truncated, so two passwords sharing a 72-byte prefix would both match.
MAX_PASSWORD_BYTES = 72


class UserCreate(BaseModel):
    # Unknown fields such as "role" are dropped: nobody can self-register as admin.
    model_config = ConfigDict(extra="ignore")

    name: str
    email: str
    password: str

    @field_validator("name")
    @classmethod
    def name_must_not_be_blank(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("Name must not be blank")
        if len(value) > MAX_NAME_LENGTH:
            raise ValueError(f"Name must be at most {MAX_NAME_LENGTH} characters")
        return value

    @field_validator("email")
    @classmethod
    def email_must_be_valid(cls, value: str) -> str:
        try:
            # Deliverability (DNS) checks would make registration depend on the network.
            validate_email(value.strip(), check_deliverability=False)
        except EmailNotValidError as exc:
            raise ValueError("Invalid email address") from exc
        return value.strip().lower()

    @field_validator("password")
    @classmethod
    def password_must_be_long_enough(cls, value: str) -> str:
        if len(value) < MIN_PASSWORD_LENGTH:
            raise ValueError(f"Password must be at least {MIN_PASSWORD_LENGTH} characters")
        if len(value.encode("utf-8")) > MAX_PASSWORD_BYTES:
            raise ValueError(f"Password must be at most {MAX_PASSWORD_BYTES} bytes")
        if "\x00" in value:
            # bcrypt can't hash a NUL byte; refuse it here rather than fail later.
            raise ValueError("Password must not contain NUL characters")
        return value


class UserPublic(BaseModel):
    """The only shape in which a user ever leaves the API (no password hash)."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    email: str
    role: UserRole
    created_at: datetime


class LoginRequest(BaseModel):
    email: str
    password: str

    @field_validator("email")
    @classmethod
    def normalise_email(cls, value: str) -> str:
        # No format validation here: a malformed email simply won't match a user,
        # and a distinct error would leak more than "invalid credentials".
        return value.strip().lower()


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserPublic
