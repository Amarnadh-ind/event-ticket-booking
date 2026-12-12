"""Upper bounds on free-text input.

Without them, over-long values either fail deep in the database or, for
passwords, are silently truncated by bcrypt at 72 bytes, which would let two
different passwords unlock the same account.
"""

from datetime import datetime, timedelta, timezone

import pytest

REGISTER_URL = "/api/auth/register"


def register(client, **overrides):
    payload = {"name": "Asha Rao", "email": "asha@example.com", "password": "s3cure-pass"}
    payload.update(overrides)
    return client.post(REGISTER_URL, json=payload)


def test_name_longer_than_100_characters_is_rejected(client):
    response = register(client, name="A" * 101)

    assert response.status_code == 400
    assert response.json() == {"error": "Name must be at most 100 characters"}


def test_name_of_exactly_100_characters_is_accepted(client):
    assert register(client, name="A" * 100).status_code == 201


def test_password_longer_than_72_bytes_is_rejected(client):
    response = register(client, password="p" * 73)

    assert response.status_code == 400
    assert response.json() == {"error": "Password must be at most 72 bytes"}


def test_password_limit_counts_bytes_not_characters(client):
    # 37 x "é" is 37 characters but 74 UTF-8 bytes.
    assert register(client, password="é" * 37).status_code == 400


def test_password_of_exactly_72_bytes_is_accepted(client):
    assert register(client, password="p" * 72).status_code == 201


@pytest.mark.parametrize("field", ["name", "venue"])
def test_event_text_longer_than_200_characters_is_rejected(client, admin_headers, field):
    payload = {
        "event_code": "LONG-1", "name": "Rock Night", "venue": "Arena", "category": "concert",
        "date_time": (datetime.now(timezone.utc) + timedelta(days=3)).isoformat(),
        "price": 100, "seats_available": 10,
    }
    payload[field] = "x" * 201

    response = client.post("/api/events", json=payload, headers=admin_headers)

    assert response.status_code == 400
    assert response.json() == {"error": f"{field.capitalize()} must be at most 200 characters"}
