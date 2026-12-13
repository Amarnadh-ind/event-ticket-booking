"""Admin seeding: the spec has no admin sign-up, so one admin is created at
startup from ADMIN_EMAIL / ADMIN_PASSWORD if no admin exists yet."""

import pytest
from fastapi.testclient import TestClient

from app.main import create_app
from app.models import User, UserRole

ADMIN_EMAIL = "Root@Example.com"
ADMIN_PASSWORD = "admin-pass-123"


@pytest.fixture
def admin_settings(settings):
    return settings.model_copy(
        update={"admin_name": "Site Admin", "admin_email": ADMIN_EMAIL, "admin_password": ADMIN_PASSWORD}
    )


def users(app) -> list[User]:
    with app.state.session_factory() as session:
        return list(session.query(User).order_by(User.id))


def test_startup_creates_the_admin_from_settings(admin_settings):
    app = create_app(admin_settings)

    [admin] = users(app)
    assert admin.role is UserRole.ADMIN
    assert admin.name == "Site Admin"
    assert admin.email == "root@example.com"
    app.state.engine.dispose()


def test_seeded_admin_can_log_in_and_use_admin_endpoints(admin_settings):
    app = create_app(admin_settings)
    with TestClient(app) as client:
        login = client.post("/api/auth/login", json={"email": ADMIN_EMAIL, "password": ADMIN_PASSWORD})

        assert login.status_code == 200
        assert login.json()["user"]["role"] == "admin"
    app.state.engine.dispose()


def test_admin_password_is_stored_hashed(admin_settings):
    app = create_app(admin_settings)

    [admin] = users(app)
    assert admin.password_hash != ADMIN_PASSWORD
    assert app.state.password_hasher.verify(ADMIN_PASSWORD, admin.password_hash)
    app.state.engine.dispose()


def test_restarting_does_not_create_a_second_admin(admin_settings):
    create_app(admin_settings).state.engine.dispose()
    app = create_app(admin_settings)

    assert len(users(app)) == 1
    app.state.engine.dispose()


def test_no_admin_is_created_when_one_already_exists(admin_settings):
    first = create_app(admin_settings)
    first.state.engine.dispose()
    other = admin_settings.model_copy(update={"admin_email": "second@example.com"})

    app = create_app(other)

    assert [u.email for u in users(app)] == ["root@example.com"]
    app.state.engine.dispose()


def test_nothing_is_seeded_when_credentials_are_not_configured(settings):
    app = create_app(settings)

    assert users(app) == []
    app.state.engine.dispose()


def test_an_existing_regular_user_is_never_promoted(settings, admin_settings):
    # Otherwise anyone who registered the admin email first would become admin
    # with a password of their own choosing.
    app = create_app(settings)
    with TestClient(app) as client:
        client.post(
            "/api/auth/register",
            json={"name": "Squatter", "email": ADMIN_EMAIL, "password": "squatter-pass"},
        )
    app.state.engine.dispose()

    restarted = create_app(admin_settings)

    [user] = users(restarted)
    assert user.role is UserRole.USER
    assert user.name == "Squatter"
    restarted.state.engine.dispose()


def test_a_too_short_admin_password_stops_startup(admin_settings):
    weak = admin_settings.model_copy(update={"admin_password": "short"})

    with pytest.raises(ValueError, match="ADMIN_PASSWORD"):
        create_app(weak)
