"""DELETE /api/events/{id} must never destroy a confirmed (paid) booking."""

import pytest

from tests.factories import insert_event


def book(client, headers, event_id, tickets=1) -> int:
    response = client.post(f"/api/events/{event_id}/book", json={"tickets": tickets}, headers=headers)
    assert response.status_code == 201, response.text
    return response.json()["id"]


def cancel(client, headers, booking_id) -> None:
    assert client.post(f"/api/bookings/{booking_id}/cancel", headers=headers).status_code == 200


@pytest.fixture
def event_id(app) -> int:
    return insert_event(app, "ROCK", seats=10)


def test_event_with_a_confirmed_booking_cannot_be_deleted(client, admin_headers, user_headers, event_id):
    book(client, user_headers, event_id)

    response = client.delete(f"/api/events/{event_id}", headers=admin_headers)

    assert response.status_code == 409
    assert response.json() == {
        "error": "Event has confirmed bookings; they must be cancelled before it can be deleted"
    }


def test_blocked_delete_leaves_event_and_bookings_intact(client, admin_headers, user_headers, event_id):
    booking_id = book(client, user_headers, event_id, tickets=2)

    client.delete(f"/api/events/{event_id}", headers=admin_headers)

    events = client.get("/api/events", headers=user_headers).json()
    assert [(e["id"], e["seats_available"]) for e in events] == [(event_id, 8)]
    mine = client.get("/api/bookings/me", headers=user_headers).json()
    assert [(b["id"], b["status"]) for b in mine] == [(booking_id, "confirmed")]


def test_one_confirmed_booking_among_cancelled_ones_still_blocks(client, admin_headers, user_headers, event_id):
    cancel(client, user_headers, book(client, user_headers, event_id))
    book(client, user_headers, event_id)

    assert client.delete(f"/api/events/{event_id}", headers=admin_headers).status_code == 409


def test_event_whose_bookings_are_all_cancelled_can_be_deleted(client, admin_headers, user_headers, event_id):
    cancel(client, user_headers, book(client, user_headers, event_id))

    response = client.delete(f"/api/events/{event_id}", headers=admin_headers)

    assert response.status_code == 204
    # Cancelled bookings carry no money and point at an event that no longer
    # exists, so they go with it.
    assert client.get("/api/bookings/me", headers=user_headers).json() == []
