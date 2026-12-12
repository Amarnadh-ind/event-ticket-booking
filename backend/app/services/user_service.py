from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.errors import ConflictError, UnauthorizedError
from app.models.user import User, UserRole
from app.schemas.user import UserCreate
from app.security import PasswordHasher


class EmailAlreadyRegisteredError(ConflictError):
    def __init__(self):
        super().__init__("Email is already registered")


class InvalidCredentialsError(UnauthorizedError):
    def __init__(self):
        super().__init__("Invalid email or password")


def register_user(db: Session, hasher: PasswordHasher, data: UserCreate) -> User:
    if db.scalar(select(User.id).where(User.email == data.email)) is not None:
        raise EmailAlreadyRegisteredError()

    user = User(
        name=data.name,
        email=data.email,
        password_hash=hasher.hash(data.password),
        role=UserRole.USER,
    )
    db.add(user)
    try:
        db.commit()
    except IntegrityError as exc:
        # Two concurrent registrations can both pass the pre-check above;
        # the unique index is the real guarantee.
        db.rollback()
        raise EmailAlreadyRegisteredError() from exc
    db.refresh(user)
    return user


def authenticate_user(db: Session, hasher: PasswordHasher, email: str, password: str) -> User:
    user = db.scalar(select(User).where(User.email == email))
    if not hasher.verify(password, user.password_hash if user else None):
        raise InvalidCredentialsError()
    return user
