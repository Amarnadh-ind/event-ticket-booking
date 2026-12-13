"""PUT /api/events/{id} and DELETE /api/events/{id} (admin only)"""

from datetime import datetime, timedelta, timezone

import pytest

from tests.factories import insert_event
from tests.isotime import parse_iso


def event_url(event_id) -> str:
    return f"/api/events/{event_id}"


def in_days(days: int) -> str:
    return (datetime.now(timezone.utc) + timedelta(days=days)).replace(microsecond=0).isoformat()


@pytest.fixture
def event_id(app) -> int:
    return insert_event(app, "ROCK-2027", name="Rock Night", price="1500.00", seats=200)


# --- update -----------------------------------------------------------------


def test_admin_updates_given_fields_and_keeps_the_rest(client, admin_headers, event_id):
    response = client.put(
        event_url(event_id), json={"name": "Rock Night II", "price": 1750}, headers=admin_headers
    )

    assert response.status_code == 200
    body = response.json()
    assert body["id"] == event_id
    assert body["name"] == "Rock Night II"
    assert body["price"] == 1750.0
    assert body["event_code"] == "ROCK-2027"
    assert body["seats_available"] == 200


def test_update_is_persisted(client, admin_headers, user_headers, event_id):
    client.put(event_url(event_id), json={"venue": "New Venue"}, headers=admin_headers)

    listed = client.get("/api/events", headers=user_headers).json()

    assert listed[0]["venue"] == "New Venue"


def test_update_applies_the_same_normalisation_as_create(client, admin_headers, event_id):
    ist = timezone(timedelta(hours=5, minutes=30))
    local = (datetime.now(ist) + timedelta(days=3)).replace(microsecond=0)

    body = client.put(
        event_url(event_id),
        json={"event_code": " rock-2028 ", "date_time": local.isoformat()},
        headers=admin_headers,
    ).json()

    assert body["event_code"] == "ROCK-2028"
    assert parse_iso(body["date_time"]).utcoffset() == timedelta(0)
    assert parse_iso(body["date_time"]) == local


def test_update_to_another_events_code_is_409(app, client, admin_headers, event_id):
    insert_event(app, "JAZZ-2027")

    response = client.put(event_url(event_id), json={"event_code": "jazz-2027"}, headers=admin_headers)

    assert response.status_code == 409
    assert response.json() == {"error": "Event code 'JAZZ-2027' already exists"}


def test_update_keeping_its_own_code_is_not_a_conflict(client, admin_headers, event_id):
    response = client.put(
        event_url(event_id), json={"event_code": "ROCK-2027", "name": "Same code"}, headers=admin_headers
    )

    assert response.status_code == 200


def test_failed_update_leaves_the_event_unchanged(app, client, admin_headers, user_headers, event_id):
    insert_event(app, "JAZZ-2027")

    response = client.put(
        event_url(event_id), json={"name": "Should not stick", "event_code": "JAZZ-2027"},
        headers=admin_headers,
    )

    assert response.status_code == 409
    names = [e["name"] for e in client.get("/api/events", headers=user_headers).json()]
    assert "Rock Night" in names
    assert "Should not stick" not in names


def test_seats_cannot_be_set_through_update(client, admin_headers, event_id):
    # Seat counts only move through bookings, cancellations and add-seats, so
    # an edit form can never silently overwrite seats sold in the meantime.
    response = client.put(event_url(event_id), json={"seats_available": 5}, headers=admin_headers)

    assert response.status_code == 400
    assert "add-seats" in response.json()["error"]


@pytest.mark.parametrize(
    "payload, expected_fragment",
    [
        ({}, "at least one field"),
        ({"price": -10}, "price"),
        ({"name": "  "}, "name"),
        ({"category": "opera"}, "category"),
        ({"event_code": "x"}, "event code"),
        ({"date_time": "2030-01-01T10:00:00"}, "timezone"),
        ({"date_time": "2020-01-01T10:00:00Z"}, "future"),
        ({"name": None}, "name"),
    ],
)
def test_invalid_updates_are_400(client, admin_headers, event_id, payload, expected_fragment):
    response = client.put(event_url(event_id), json=payload, headers=admin_headers)

    assert response.status_code == 400
    assert expected_fragment in response.json()["error"].lower()


def test_update_unknown_event_is_404(client, admin_headers):
    response = client.put(event_url(9999), json={"name": "Ghost"}, headers=admin_headers)

    assert response.status_code == 404
    assert response.json() == {"error": "Event not found"}


def test_update_with_non_numeric_id_is_400(client, admin_headers):
    response = client.put(event_url("abc"), json={"name": "x"}, headers=admin_headers)

    assert response.status_code == 400


def test_update_requires_admin(client, user_headers, event_id):
    response = client.put(event_url(event_id), json={"name": "Nope"}, headers=user_headers)

    assert response.status_code == 403


def test_update_requires_authentication(client, event_id):
    assert client.put(event_url(event_id), json={"name": "Nope"}).status_code == 401


# --- delete -----------------------------------------------------------------


def test_admin_deletes_event_with_204(client, admin_headers, user_headers, event_id):
    response = client.delete(event_url(event_id), headers=admin_headers)

    assert response.status_code == 204
    assert response.content == b""
    assert client.get("/api/events", headers=user_headers).json() == []


def test_deleted_event_code_can_be_reused(client, admin_headers, event_id):
    client.delete(event_url(event_id), headers=admin_headers)

    response = client.post(
        "/api/events",
        json={
            "event_code": "ROCK-2027", "name": "Reborn", "venue": "Arena", "category": "concert",
            "date_time": in_days(5), "price": 100, "seats_available": 10,
        },
        headers=admin_headers,
    )

    assert response.status_code == 201


def test_delete_unknown_event_is_404(client, admin_headers):
    response = client.delete(event_url(9999), headers=admin_headers)

    assert response.status_code == 404
    assert response.json() == {"error": "Event not found"}


def test_delete_twice_is_404_the_second_time(client, admin_headers, event_id):
    assert client.delete(event_url(event_id), headers=admin_headers).status_code == 204

    assert client.delete(event_url(event_id), headers=admin_headers).status_code == 404


def test_delete_requires_admin(client, user_headers, event_id):
    assert client.delete(event_url(event_id), headers=user_headers).status_code == 403


def test_delete_requires_authentication(client, event_id):
    assert client.delete(event_url(event_id)).status_code == 401
