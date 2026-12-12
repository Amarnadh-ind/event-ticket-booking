import pytest
from fastapi.testclient import TestClient

from app.config import Settings
from app.main import create_app


@pytest.fixture
def settings(tmp_path) -> Settings:
    # A fresh file-based SQLite database per test keeps tests isolated while
    # exercising the same engine type the app uses in development.
    return Settings(
        _env_file=None,
        database_url=f"sqlite:///{tmp_path / 'test.db'}",
        jwt_secret_key="test-secret-key-that-is-long-enough-for-hs256",
        admin_email=None,
        admin_password=None,
    )


@pytest.fixture
def app(settings):
    application = create_app(settings)
    yield application
    application.state.engine.dispose()


@pytest.fixture
def client(app) -> TestClient:
    with TestClient(app) as test_client:
        yield test_client


ADMIN_EMAIL = "admin@example.com"
USER_EMAIL = "asha@example.com"
TEST_PASSWORD = "s3cure-pass"


def _login(client: TestClient, email: str) -> str:
    response = client.post("/api/auth/login", json={"email": email, "password": TEST_PASSWORD})
    assert response.status_code == 200, response.text
    return response.json()["access_token"]


def auth_header(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


@pytest.fixture
def admin_headers(app, client) -> dict[str, str]:
    # There is deliberately no API for creating admins, so insert one directly.
    from app.models import User, UserRole
    from app.security import hash_password

    with app.state.session_factory() as session:
        session.add(
            User(
                name="Admin",
                email=ADMIN_EMAIL,
                password_hash=hash_password(TEST_PASSWORD),
                role=UserRole.ADMIN,
            )
        )
        session.commit()
    return auth_header(_login(client, ADMIN_EMAIL))


@pytest.fixture
def user_headers(client) -> dict[str, str]:
    response = client.post(
        "/api/auth/register",
        json={"name": "Asha Rao", "email": USER_EMAIL, "password": TEST_PASSWORD},
    )
    assert response.status_code == 201, response.text
    return auth_header(_login(client, USER_EMAIL))
