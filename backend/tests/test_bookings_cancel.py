"""POST /api/bookings/{id}/cancel"""

from datetime import timedelta

import pytest

from tests.conftest import TEST_PASSWORD, auth_header
from tests.factories import insert_event


def cancel_url(booking_id) -> str:
    return f"/api/bookings/{booking_id}/cancel"


def book(client, headers, event_id, tickets) -> int:
    response = client.post(f"/api/events/{event_id}/book", json={"tickets": tickets}, headers=headers)
    assert response.status_code == 201, response.text
    return response.json()["id"]


def seats_left(app, event_id) -> int:
    from app.models import Event

    with app.state.session_factory() as session:
        return session.get(Event, event_id).seats_available


def move_event_start(app, event_id, delta: timedelta) -> None:
    from app.models import Event

    with app.state.session_factory() as session:
        event = session.get(Event, event_id)
        event.date_time = event.date_time + delta
        session.commit()


@pytest.fixture
def other_user_headers(client) -> dict[str, str]:
    client.post(
        "/api/auth/register",
        json={"name": "Ravi Kumar", "email": "ravi@example.com", "password": TEST_PASSWORD},
    )
    token = client.post(
        "/api/auth/login", json={"email": "ravi@example.com", "password": TEST_PASSWORD}
    ).json()["access_token"]
    return auth_header(token)


@pytest.fixture
def event_id(app) -> int:
    return insert_event(app, "ROCK", starts_in=timedelta(days=3), seats=10)


@pytest.fixture
def booking_id(client, user_headers, event_id) -> int:
    return book(client, user_headers, event_id, tickets=4)


# --- happy path -------------------------------------------------------------


def test_owner_cancels_and_gets_the_cancelled_booking(client, user_headers, booking_id):
    response = client.post(cancel_url(booking_id), headers=user_headers)

    assert response.status_code == 200
    body = response.json()
    assert body["id"] == booking_id
    assert body["status"] == "cancelled"
    assert body["tickets"] == 4


def test_cancelling_returns_the_tickets_to_seats_available(app, client, user_headers, event_id, booking_id):
    assert seats_left(app, event_id) == 6

    client.post(cancel_url(booking_id), headers=user_headers)

    assert seats_left(app, event_id) == 10


def test_cancelled_booking_shows_as_cancelled_in_my_bookings(client, user_headers, booking_id):
    client.post(cancel_url(booking_id), headers=user_headers)

    mine = client.get("/api/bookings/me", headers=user_headers).json()

    assert [(b["id"], b["status"]) for b in mine] == [(booking_id, "cancelled")]


def test_released_seats_can_be_booked_again(client, user_headers, other_user_headers, event_id):
    sold_out_booking = book(client, user_headers, event_id, tickets=10)
    client.post(cancel_url(sold_out_booking), headers=user_headers)

    response = client.post(
        f"/api/events/{event_id}/book", json={"tickets": 10}, headers=other_user_headers
    )

    assert response.status_code == 201


# --- rules ------------------------------------------------------------------


def test_booking_cannot_be_cancelled_twice(app, client, user_headers, event_id, booking_id):
    client.post(cancel_url(booking_id), headers=user_headers)

    response = client.post(cancel_url(booking_id), headers=user_headers)

    assert response.status_code == 409
    assert response.json() == {"error": "Booking is already cancelled"}
    assert seats_left(app, event_id) == 10


def test_only_the_owner_can_cancel(app, client, other_user_headers, event_id, booking_id):
    response = client.post(cancel_url(booking_id), headers=other_user_headers)

    assert response.status_code == 403
    assert response.json() == {"error": "You can only cancel your own bookings"}
    assert seats_left(app, event_id) == 6


def test_even_an_admin_cannot_cancel_someone_elses_booking(client, admin_headers, booking_id):
    assert client.post(cancel_url(booking_id), headers=admin_headers).status_code == 403


def test_booking_cannot_be_cancelled_once_the_event_has_started(
    app, client, user_headers, event_id, booking_id
):
    move_event_start(app, event_id, -timedelta(days=4))

    response = client.post(cancel_url(booking_id), headers=user_headers)

    assert response.status_code == 400
    assert response.json() == {"error": "Event has already started; booking can no longer be cancelled"}
    assert seats_left(app, event_id) == 6


# --- addressing and auth ----------------------------------------------------


def test_cancel_unknown_booking_is_404(client, user_headers):
    response = client.post(cancel_url(9999), headers=user_headers)

    assert response.status_code == 404
    assert response.json() == {"error": "Booking not found"}


def test_cancel_with_non_numeric_id_is_400(client, user_headers):
    assert client.post(cancel_url("abc"), headers=user_headers).status_code == 400


def test_cancel_requires_authentication(client, booking_id):
    assert client.post(cancel_url(booking_id)).status_code == 401
