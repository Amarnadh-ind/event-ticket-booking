"""POST /api/events/{id}/book"""

from datetime import datetime, timedelta, timezone
from decimal import Decimal

import pytest
from jose import jwt

from tests.factories import insert_event
from tests.isotime import parse_iso


def book_url(event_id) -> str:
    return f"/api/events/{event_id}/book"


def seats_left(client, headers, event_id) -> int:
    events = client.get("/api/events", headers=headers).json()
    return next(e["seats_available"] for e in events if e["id"] == event_id)


def user_id_of(headers) -> int:
    return int(jwt.get_unverified_claims(headers["Authorization"].split()[1])["sub"])


def stored_bookings(app):
    # Imported lazily so this module still collects before the model exists.
    from app.models import Booking

    with app.state.session_factory() as session:
        return {booking.id: booking for booking in session.query(Booking)}


@pytest.fixture
def event_id(app) -> int:
    return insert_event(app, "ROCK", price="1500.50", seats=10)


# --- happy path -------------------------------------------------------------


def test_booking_returns_201_with_the_full_booking_record(client, user_headers, event_id):
    response = client.post(book_url(event_id), json={"tickets": 2}, headers=user_headers)

    assert response.status_code == 201
    body = response.json()
    assert isinstance(body["id"], int)
    assert body["user_id"] == user_id_of(user_headers)
    assert body["event_id"] == event_id
    assert body["tickets"] == 2
    assert body["total_price"] == 3001.00
    assert body["status"] == "confirmed"
    booked_at = parse_iso(body["booked_at"])
    assert booked_at.utcoffset() == timedelta(0)
    assert abs(datetime.now(timezone.utc) - booked_at) < timedelta(minutes=1)


def test_booking_embeds_the_event_for_display(client, user_headers, event_id):
    body = client.post(book_url(event_id), json={"tickets": 1}, headers=user_headers).json()

    assert body["event"]["id"] == event_id
    assert body["event"]["event_code"] == "ROCK"
    assert body["event"]["seats_available"] == 9


def test_booking_decreases_seats_available(client, user_headers, event_id):
    client.post(book_url(event_id), json={"tickets": 3}, headers=user_headers)

    assert seats_left(client, user_headers, event_id) == 7


def test_booking_exactly_the_remaining_seats_sells_out_the_event(client, user_headers, event_id):
    response = client.post(book_url(event_id), json={"tickets": 10}, headers=user_headers)

    assert response.status_code == 201
    assert seats_left(client, user_headers, event_id) == 0


def test_same_user_can_book_the_same_event_more_than_once(client, user_headers, event_id):
    first = client.post(book_url(event_id), json={"tickets": 1}, headers=user_headers)
    second = client.post(book_url(event_id), json={"tickets": 2}, headers=user_headers)

    assert (first.status_code, second.status_code) == (201, 201)
    assert first.json()["id"] != second.json()["id"]
    assert seats_left(client, user_headers, event_id) == 7


def test_admins_can_book_too(client, admin_headers, event_id):
    assert client.post(book_url(event_id), json={"tickets": 1}, headers=admin_headers).status_code == 201


def test_total_price_is_frozen_at_booking_time(app, client, admin_headers, user_headers, event_id):
    booking_id = client.post(book_url(event_id), json={"tickets": 2}, headers=user_headers).json()["id"]

    client.put(f"/api/events/{event_id}", json={"price": 9999}, headers=admin_headers)

    assert stored_bookings(app)[booking_id].total_price == Decimal("3001.00")


def test_booking_is_persisted(app, client, user_headers, event_id):
    booking_id = client.post(book_url(event_id), json={"tickets": 4}, headers=user_headers).json()["id"]

    stored = stored_bookings(app)[booking_id]
    assert (stored.event_id, stored.tickets, stored.status.value) == (event_id, 4, "confirmed")
    assert stored.user_id == user_id_of(user_headers)


# --- invalid ticket counts never touch seats ---------------------------------


@pytest.mark.parametrize(
    "payload",
    [
        {"tickets": 0},
        {"tickets": -1},
        {"tickets": 2.5},
        {"tickets": "2"},
        {"tickets": True},
        {"tickets": None},
        {},
    ],
    ids=["zero", "negative", "fraction", "string", "boolean", "null", "missing"],
)
def test_invalid_ticket_counts_are_400_and_seats_are_unchanged(client, user_headers, event_id, payload):
    response = client.post(book_url(event_id), json=payload, headers=user_headers)

    assert response.status_code == 400
    assert "tickets" in response.json()["error"].lower()
    assert seats_left(client, user_headers, event_id) == 10


def test_more_tickets_than_seats_is_400_and_seats_are_unchanged(client, user_headers, event_id):
    response = client.post(book_url(event_id), json={"tickets": 11}, headers=user_headers)

    assert response.status_code == 400
    assert response.json() == {"error": "Only 10 seats available"}
    assert seats_left(client, user_headers, event_id) == 10


def test_sold_out_event_cannot_be_booked(app, client, user_headers):
    sold_out = insert_event(app, "SOLD", seats=0)

    response = client.post(book_url(sold_out), json={"tickets": 1}, headers=user_headers)

    assert response.status_code == 400
    assert response.json() == {"error": "Event is sold out"}


def test_event_that_has_started_cannot_be_booked(app, client, user_headers):
    started = insert_event(app, "PAST", starts_in=timedelta(minutes=-1))

    response = client.post(book_url(started), json={"tickets": 1}, headers=user_headers)

    assert response.status_code == 400
    assert response.json() == {"error": "Event has already started"}


def test_rejected_booking_is_not_stored(app, client, user_headers, event_id):
    client.post(book_url(event_id), json={"tickets": 50}, headers=user_headers)

    assert stored_bookings(app) == {}


# --- addressing and auth ----------------------------------------------------


def test_booking_unknown_event_is_404(client, user_headers):
    response = client.post(book_url(9999), json={"tickets": 1}, headers=user_headers)

    assert response.status_code == 404
    assert response.json() == {"error": "Event not found"}


def test_booking_requires_authentication(client, event_id):
    assert client.post(book_url(event_id), json={"tickets": 1}).status_code == 401
