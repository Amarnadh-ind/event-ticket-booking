from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.errors import ConflictError
from app.models.user import User, UserRole
from app.schemas.user import UserCreate
from app.security import hash_password


class EmailAlreadyRegisteredError(ConflictError):
    def __init__(self):
        super().__init__("Email is already registered")


def register_user(db: Session, data: UserCreate) -> User:
    if db.scalar(select(User.id).where(User.email == data.email)) is not None:
        raise EmailAlreadyRegisteredError()

    user = User(
        name=data.name,
        email=data.email,
        password_hash=hash_password(data.password),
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
