"""Application factory."""

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app import models  # noqa: F401  (registers tables before create_all)
from app.config import Settings, get_settings
from app.database import Base, build_engine, build_session_factory
from app.errors import register_error_handlers
from app.routers import auth, bookings, events
from app.security import PasswordHasher
from app.seed import seed_admin


def create_app(settings: Settings | None = None) -> FastAPI:
    settings = settings or get_settings()

    app = FastAPI(title="Event Ticket Booking API", version="0.1.0")
    app.state.settings = settings
    app.state.password_hasher = PasswordHasher(rounds=settings.bcrypt_rounds)

    engine = build_engine(settings.database_url)
    Base.metadata.create_all(engine)
    app.state.engine = engine
    app.state.session_factory = build_session_factory(engine)
    try:
        seed_admin(app.state.session_factory, app.state.password_hasher, settings)
    except Exception:
        # Startup is aborting; don't leak the pooled database connections.
        engine.dispose()
        raise

    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origin_list,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    register_error_handlers(app)
    app.include_router(auth.router)
    app.include_router(events.router)
    app.include_router(bookings.router)

    return app
