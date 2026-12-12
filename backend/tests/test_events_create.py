"""POST /api/events (admin only)"""

from datetime import datetime, timedelta, timezone

import pytest
from jose import jwt

from tests.conftest import auth_header

EVENTS_URL = "/api/events"


def future(days: int = 30) -> str:
    return (datetime.now(timezone.utc) + timedelta(days=days)).replace(microsecond=0).isoformat()


def event_payload(**overrides):
    payload = {
        "event_code": "ROCK-2027",
        "name": "Rock Night",
        "venue": "Hyderabad Arena",
        "category": "concert",
        "date_time": future(),
        "price": 1500.50,
        "seats_available": 200,
    }
    payload.update(overrides)
    return payload


# --- happy path -------------------------------------------------------------


def test_admin_creates_event_and_gets_201_with_full_record(client, admin_headers):
    payload = event_payload()

    response = client.post(EVENTS_URL, json=payload, headers=admin_headers)

    assert response.status_code == 201
    body = response.json()
    assert isinstance(body["id"], int)
    assert body["event_code"] == "ROCK-2027"
    assert body["name"] == "Rock Night"
    assert body["venue"] == "Hyderabad Arena"
    assert body["category"] == "concert"
    assert body["price"] == 1500.50
    assert body["seats_available"] == 200
    assert datetime.fromisoformat(body["date_time"]) == datetime.fromisoformat(payload["date_time"])
    assert datetime.fromisoformat(body["created_at"]).utcoffset() == timedelta(0)


def test_event_date_time_is_converted_to_utc(client, admin_headers):
    ist = timezone(timedelta(hours=5, minutes=30))
    local = (datetime.now(ist) + timedelta(days=10)).replace(hour=19, minute=30, second=0, microsecond=0)

    body = client.post(
        EVENTS_URL, json=event_payload(date_time=local.isoformat()), headers=admin_headers
    ).json()

    returned = datetime.fromisoformat(body["date_time"])
    assert returned.utcoffset() == timedelta(0)
    assert returned == local


def test_event_code_is_normalised_to_uppercase(client, admin_headers):
    body = client.post(
        EVENTS_URL, json=event_payload(event_code="  rock-2027 "), headers=admin_headers
    ).json()

    assert body["event_code"] == "ROCK-2027"


def test_event_can_be_created_with_zero_seats(client, admin_headers):
    response = client.post(EVENTS_URL, json=event_payload(seats_available=0), headers=admin_headers)

    assert response.status_code == 201


# --- unique event code ------------------------------------------------------


def test_duplicate_event_code_is_rejected_with_409(client, admin_headers):
    client.post(EVENTS_URL, json=event_payload(), headers=admin_headers)

    response = client.post(EVENTS_URL, json=event_payload(name="Other"), headers=admin_headers)

    assert response.status_code == 409
    assert response.json() == {"error": "Event code 'ROCK-2027' already exists"}


def test_duplicate_event_code_check_ignores_case(client, admin_headers):
    client.post(EVENTS_URL, json=event_payload(), headers=admin_headers)

    response = client.post(
        EVENTS_URL, json=event_payload(event_code="rock-2027"), headers=admin_headers
    )

    assert response.status_code == 409


# --- authentication and authorisation ---------------------------------------


def test_create_event_without_token_is_401(client):
    response = client.post(EVENTS_URL, json=event_payload())

    assert response.status_code == 401
    assert set(response.json()) == {"error"}


def test_create_event_with_malformed_token_is_401(client):
    response = client.post(EVENTS_URL, json=event_payload(), headers=auth_header("not.a.jwt"))

    assert response.status_code == 401


def test_create_event_with_expired_token_is_401(client, settings, admin_headers):
    expired = jwt.encode(
        {"sub": "1", "role": "admin", "exp": datetime.now(timezone.utc) - timedelta(minutes=1)},
        settings.jwt_secret_key,
        algorithm=settings.jwt_algorithm,
    )

    response = client.post(EVENTS_URL, json=event_payload(), headers=auth_header(expired))

    assert response.status_code == 401


def test_create_event_with_token_signed_by_another_key_is_401(client, settings, admin_headers):
    forged = jwt.encode(
        {"sub": "1", "role": "admin", "exp": datetime.now(timezone.utc) + timedelta(minutes=5)},
        "some-other-secret",
        algorithm=settings.jwt_algorithm,
    )

    response = client.post(EVENTS_URL, json=event_payload(), headers=auth_header(forged))

    assert response.status_code == 401


def test_create_event_as_regular_user_is_403(client, user_headers):
    response = client.post(EVENTS_URL, json=event_payload(), headers=user_headers)

    assert response.status_code == 403
    assert response.json() == {"error": "Admin privileges required"}


def test_role_is_read_from_database_not_trusted_from_token(client, settings, user_headers):
    # A validly signed token claiming "admin" must not grant admin rights to a
    # user whose stored role is "user" (e.g. after a demotion).
    user_id = jwt.get_unverified_claims(user_headers["Authorization"].split()[1])["sub"]
    escalated = jwt.encode(
        {"sub": user_id, "role": "admin", "exp": datetime.now(timezone.utc) + timedelta(minutes=5)},
        settings.jwt_secret_key,
        algorithm=settings.jwt_algorithm,
    )

    response = client.post(EVENTS_URL, json=event_payload(), headers=auth_header(escalated))

    assert response.status_code == 403


# --- validation -------------------------------------------------------------


@pytest.mark.parametrize(
    "overrides, expected_fragment",
    [
        ({"price": -1}, "price"),
        ({"seats_available": -5}, "seats"),
        ({"seats_available": 2.5}, "seats"),
        ({"name": "   "}, "name"),
        ({"venue": ""}, "venue"),
        ({"category": "wrestling"}, "category"),
        ({"event_code": "bad code!"}, "event code"),
        ({"date_time": "2030-01-01T10:00:00"}, "timezone"),
        ({"date_time": "not-a-date"}, "date_time"),
    ],
)
def test_invalid_event_fields_are_rejected_with_400(client, admin_headers, overrides, expected_fragment):
    response = client.post(EVENTS_URL, json=event_payload(**overrides), headers=admin_headers)

    assert response.status_code == 400
    assert expected_fragment in response.json()["error"].lower()


def test_event_in_the_past_cannot_be_created(client, admin_headers):
    past = (datetime.now(timezone.utc) - timedelta(hours=1)).isoformat()

    response = client.post(EVENTS_URL, json=event_payload(date_time=past), headers=admin_headers)

    assert response.status_code == 400
    assert "future" in response.json()["error"].lower()


def test_missing_fields_are_rejected_with_400(client, admin_headers):
    response = client.post(EVENTS_URL, json={"name": "Only a name"}, headers=admin_headers)

    assert response.status_code == 400
