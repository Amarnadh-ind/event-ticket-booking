"""GET /api/bookings/me"""

from datetime import timedelta

import pytest

from tests.conftest import TEST_PASSWORD, auth_header
from tests.factories import insert_event

MY_BOOKINGS_URL = "/api/bookings/me"


def book(client, headers, event_id, tickets=1) -> int:
    response = client.post(f"/api/events/{event_id}/book", json={"tickets": tickets}, headers=headers)
    assert response.status_code == 201, response.text
    return response.json()["id"]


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
def event_ids(app) -> tuple[int, int]:
    return insert_event(app, "ROCK", seats=50), insert_event(app, "JAZZ", seats=50)


def test_my_bookings_requires_authentication(client):
    assert client.get(MY_BOOKINGS_URL).status_code == 401


def test_my_bookings_is_empty_for_a_new_user(client, user_headers):
    response = client.get(MY_BOOKINGS_URL, headers=user_headers)

    assert response.status_code == 200
    assert response.json() == []


def test_my_bookings_lists_only_my_own_bookings(client, user_headers, other_user_headers, event_ids):
    rock, jazz = event_ids
    mine = book(client, user_headers, rock)
    book(client, other_user_headers, jazz)

    ids = [b["id"] for b in client.get(MY_BOOKINGS_URL, headers=user_headers).json()]

    assert ids == [mine]


def test_my_bookings_are_newest_first(client, user_headers, event_ids):
    rock, jazz = event_ids
    first = book(client, user_headers, rock)
    second = book(client, user_headers, jazz)
    third = book(client, user_headers, rock)

    ids = [b["id"] for b in client.get(MY_BOOKINGS_URL, headers=user_headers).json()]

    assert ids == [third, second, first]


def test_my_bookings_carry_the_booking_record_and_event(client, user_headers, event_ids):
    rock, _ = event_ids
    book(client, user_headers, rock, tickets=3)

    booking = client.get(MY_BOOKINGS_URL, headers=user_headers).json()[0]

    assert booking["tickets"] == 3
    assert booking["total_price"] == 1497.0
    assert booking["status"] == "confirmed"
    assert booking["event"]["event_code"] == "ROCK"
    assert set(booking) == {
        "id", "user_id", "event_id", "tickets", "total_price", "booked_at", "status", "event",
    }


def test_my_bookings_include_cancelled_bookings(app, client, user_headers, event_ids):
    from app.models import Booking, BookingStatus

    booking_id = book(client, user_headers, event_ids[0])
    with app.state.session_factory() as session:
        session.get(Booking, booking_id).status = BookingStatus.CANCELLED
        session.commit()

    booking = client.get(MY_BOOKINGS_URL, headers=user_headers).json()[0]

    assert booking["status"] == "cancelled"


def test_my_bookings_include_events_that_have_already_happened(app, client, user_headers):
    from app.models import Event

    event_id = insert_event(app, "SOON", starts_in=timedelta(days=1))
    book(client, user_headers, event_id)
    with app.state.session_factory() as session:
        event = session.get(Event, event_id)
        event.date_time = event.date_time - timedelta(days=2)
        session.commit()

    bookings = client.get(MY_BOOKINGS_URL, headers=user_headers).json()

    assert [b["event_id"] for b in bookings] == [event_id]
