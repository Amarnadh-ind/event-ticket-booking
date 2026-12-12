"""POST /api/auth/login"""

from datetime import datetime, timezone

from jose import jwt

LOGIN_URL = "/api/auth/login"
PASSWORD = "s3cure-pass"


def register(client, email="asha@example.com", password=PASSWORD):
    response = client.post(
        "/api/auth/register", json={"name": "Asha Rao", "email": email, "password": password}
    )
    assert response.status_code == 201
    return response.json()


def test_login_returns_bearer_token_and_profile(client):
    user = register(client)

    response = client.post(LOGIN_URL, json={"email": "asha@example.com", "password": PASSWORD})

    assert response.status_code == 200
    body = response.json()
    assert body["token_type"] == "bearer"
    assert isinstance(body["access_token"], str) and body["access_token"]
    assert body["user"] == user


def test_login_token_identifies_user_and_role_and_expires(client, settings):
    user = register(client)

    token = client.post(
        LOGIN_URL, json={"email": "asha@example.com", "password": PASSWORD}
    ).json()["access_token"]

    claims = jwt.decode(token, settings.jwt_secret_key, algorithms=[settings.jwt_algorithm])
    assert claims["sub"] == str(user["id"])
    assert claims["role"] == "user"
    assert datetime.fromtimestamp(claims["exp"], tz=timezone.utc) > datetime.now(timezone.utc)


def test_login_email_is_case_insensitive(client):
    register(client)

    response = client.post(LOGIN_URL, json={"email": " ASHA@Example.com", "password": PASSWORD})

    assert response.status_code == 200


def test_login_rejects_wrong_password_with_401(client):
    register(client)

    response = client.post(LOGIN_URL, json={"email": "asha@example.com", "password": "wrong-pass"})

    assert response.status_code == 401
    assert response.json() == {"error": "Invalid email or password"}


def test_login_unknown_email_gets_same_error_as_wrong_password(client):
    # Identical responses stop the endpoint from revealing which emails exist.
    response = client.post(LOGIN_URL, json={"email": "nobody@example.com", "password": PASSWORD})

    assert response.status_code == 401
    assert response.json() == {"error": "Invalid email or password"}


def test_login_rejects_missing_fields_with_400(client):
    response = client.post(LOGIN_URL, json={"email": "asha@example.com"})

    assert response.status_code == 400
    assert set(response.json()) == {"error"}
