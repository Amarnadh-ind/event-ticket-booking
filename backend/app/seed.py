"""Creates the first admin account from settings.

The spec has no way to sign up as an admin, so the app seeds one at startup
from ADMIN_NAME / ADMIN_EMAIL / ADMIN_PASSWORD when no admin exists yet.
Run `python -m app.seed` to seed without starting the server.
"""

import logging
import enum

from pydantic import ValidationError
from sqlalchemy import exists, select
from sqlalchemy.orm import Session, sessionmaker

from app.config import Settings
from app.models.user import User, UserRole
from app.schemas.user import UserCreate
from app.security import PasswordHasher

logger = logging.getLogger(__name__)

_ENV_NAMES = {"name": "ADMIN_NAME", "email": "ADMIN_EMAIL", "password": "ADMIN_PASSWORD"}


# (str, enum.Enum) rather than StrEnum, which only exists on Python 3.11+.
class SeedOutcome(str, enum.Enum):
    CREATED = "created"
    ADMIN_EXISTS = "admin_exists"
    NOT_CONFIGURED = "not_configured"
    EMAIL_TAKEN = "email_taken"


def seed_admin(
    session_factory: sessionmaker[Session], hasher: PasswordHasher, settings: Settings
) -> SeedOutcome:
    if not (settings.admin_email and settings.admin_password):
        logger.info("ADMIN_EMAIL/ADMIN_PASSWORD not set; skipping admin seed")
        return SeedOutcome.NOT_CONFIGURED

    # Same rules as public registration, so the admin can't have a password
    # that a normal user would be refused. Raising here stops startup: better
    # than running with an admin that is weaker than any customer.
    credentials = _validated_credentials(settings)

    with session_factory() as session:
        if session.scalar(select(exists().where(User.role == UserRole.ADMIN))):
            return SeedOutcome.ADMIN_EXISTS

        if session.scalar(select(exists().where(User.email == credentials.email))):
            # Promoting would hand admin rights to whoever registered this
            # email first, with a password of their choosing.
            logger.warning(
                "ADMIN_EMAIL %s already belongs to a regular user; not promoting it. "
                "Choose a different ADMIN_EMAIL.",
                credentials.email,
            )
            return SeedOutcome.EMAIL_TAKEN

        session.add(
            User(
                name=credentials.name,
                email=credentials.email,
                password_hash=hasher.hash(credentials.password),
                role=UserRole.ADMIN,
            )
        )
        session.commit()
        logger.info("Seeded admin account %s", credentials.email)
        return SeedOutcome.CREATED


def _validated_credentials(settings: Settings) -> UserCreate:
    try:
        return UserCreate(
            name=settings.admin_name, email=settings.admin_email, password=settings.admin_password
        )
    except ValidationError as exc:
        problems = "; ".join(
            f"{_ENV_NAMES.get(str(error['loc'][0]), error['loc'][0])}: "
            f"{error['msg'].removeprefix('Value error, ')}"
            for error in exc.errors()
        )
        # from None: the pydantic error echoes the rejected value, which here
        # is the admin password, into the startup traceback.
        raise ValueError(f"Invalid admin seed settings: {problems}") from None


if __name__ == "__main__":  # pragma: no cover - thin CLI wrapper
    from app.main import create_app

    logging.basicConfig(level=logging.INFO)
    create_app()
