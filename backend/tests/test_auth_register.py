"""POST /api/auth/register"""

from datetime import timedelta

from tests.isotime import parse_iso

REGISTER_URL = "/api/auth/register"


def valid_payload(**overrides):
    payload = {"name": "Asha Rao", "email": "asha@example.com", "password": "s3cure-pass"}
    payload.update(overrides)
    return payload


def test_register_returns_201_with_public_profile(client):
    response = client.post(REGISTER_URL, json=valid_payload())

    assert response.status_code == 201
    body = response.json()
    assert isinstance(body["id"], int)
    assert body["name"] == "Asha Rao"
    assert body["email"] == "asha@example.com"
    assert body["role"] == "user"


def test_register_never_exposes_the_password(client):
    response = client.post(REGISTER_URL, json=valid_payload())

    assert response.status_code == 201
    body = response.json()
    assert "password" not in body
    assert "password_hash" not in body


def test_register_reports_created_at_as_utc_iso_8601(client):
    created_at = client.post(REGISTER_URL, json=valid_payload()).json()["created_at"]

    parsed = parse_iso(created_at)
    assert parsed.utcoffset() == timedelta(0)


def test_register_cannot_self_assign_admin_role(client):
    response = client.post(REGISTER_URL, json=valid_payload(role="admin"))

    assert response.status_code == 201
    assert response.json()["role"] == "user"


def test_register_normalises_email_to_lowercase(client):
    response = client.post(REGISTER_URL, json=valid_payload(email="  Asha@Example.COM "))

    assert response.json()["email"] == "asha@example.com"


def test_register_rejects_duplicate_email_with_409(client):
    client.post(REGISTER_URL, json=valid_payload())

    response = client.post(REGISTER_URL, json=valid_payload(name="Someone Else"))

    assert response.status_code == 409
    assert response.json() == {"error": "Email is already registered"}


def test_register_duplicate_check_ignores_email_case(client):
    client.post(REGISTER_URL, json=valid_payload())

    response = client.post(REGISTER_URL, json=valid_payload(email="ASHA@example.com"))

    assert response.status_code == 409


def test_register_rejects_password_shorter_than_8_characters(client):
    response = client.post(REGISTER_URL, json=valid_payload(password="short7!"))

    assert response.status_code == 400
    assert "8 characters" in response.json()["error"]


def test_register_accepts_password_of_exactly_8_characters(client):
    response = client.post(REGISTER_URL, json=valid_payload(password="eight888"))

    assert response.status_code == 201


def test_register_rejects_invalid_email(client):
    response = client.post(REGISTER_URL, json=valid_payload(email="not-an-email"))

    assert response.status_code == 400
    assert "email" in response.json()["error"].lower()


def test_register_rejects_blank_name(client):
    response = client.post(REGISTER_URL, json=valid_payload(name="   "))

    assert response.status_code == 400
    assert "name" in response.json()["error"].lower()


def test_register_rejects_missing_fields_with_error_shape(client):
    response = client.post(REGISTER_URL, json={})

    assert response.status_code == 400
    assert set(response.json()) == {"error"}
