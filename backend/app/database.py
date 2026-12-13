"""Database engine, declarative base and the per-request session dependency."""

from collections.abc import Iterator

from fastapi import Request
from sqlalchemy import Engine, create_engine, event
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker


class Base(DeclarativeBase):
    pass


def build_engine(database_url: str) -> Engine:
    is_sqlite = database_url.startswith("sqlite")
    # FastAPI may serve a request on a different thread than the one that
    # opened the connection; SQLite rejects that unless told otherwise.
    connect_args = {"check_same_thread": False} if is_sqlite else {}
    # A server database (the deployed Neon Postgres) can drop idle connections
    # while it scales to zero, so check each pooled connection before use.
    engine = create_engine(database_url, connect_args=connect_args, pool_pre_ping=not is_sqlite)

    if is_sqlite:
        # SQLite ships with foreign keys disabled; turn them on per connection.
        @event.listens_for(engine, "connect")
        def _enable_foreign_keys(dbapi_connection, _record):
            cursor = dbapi_connection.cursor()
            cursor.execute("PRAGMA foreign_keys=ON")
            cursor.close()

    return engine


def build_session_factory(engine: Engine) -> sessionmaker[Session]:
    return sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)


def get_db(request: Request) -> Iterator[Session]:
    # The factory lives on app.state so each app instance (including each
    # test's app) talks to its own database without global overrides.
    session = request.app.state.session_factory()
    try:
        yield session
    finally:
        session.close()
