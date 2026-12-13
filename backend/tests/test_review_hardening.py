"""Edge cases raised in code review: each one used to end in a 500 or a lost record."""

from decimal import Decimal

import pytest

from app.config import Settings
from app.main import create_app
from app.models import Booking, BookingStatus
from app.schemas.user import MAX_PASSWORD_BYTES
from tests.conftest import TEST_PASSWORD
from tests.factories import insert_event

PASSWORD_72_BYTES = "p" * MAX_PASSWORD_BYTES


def register(client, email: str, password: str):
    return client.post("/api/auth/register", json={"name": "Asha", "email": email, "password": password})


def login(client, email: str, password: str):
    return client.post("/api/auth/login", json={"email": email, "password": password})


# --- Passwords: bcrypt only reads 72 bytes and passlib rejects NUL characters.


def test_login_rejects_a_password_longer_than_the_registered_72_bytes(client):
    assert register(client, "long@example.com", PASSWORD_72_BYTES).status_code == 201

    response = login(client, "long@example.com", PASSWORD_72_BYTES + "x")

    assert response.status_code == 401
    assert response.json() == {"error": "Invalid email or password"}


def test_login_with_exactly_72_bytes_still_works(client):
    register(client, "long@example.com", PASSWORD_72_BYTES)

    assert login(client, "long@example.com", PASSWORD_72_BYTES).status_code == 200


def test_registration_rejects_a_password_containing_a_nul_character(client):
    response = register(client, "nul@example.com", "abcdefg\x00h")

    assert response.status_code == 400
    assert response.json() == {"error": "password: Password must not contain NUL characters"}


@pytest.mark.parametrize("password", ["abcdefg\x00h", "x" * 5000])
def test_login_with_an_unusable_password_is_a_plain_401(client, password):
    register(client, "asha@example.com", TEST_PASSWORD)

    for email in ("asha@example.com", "nobody@example.com"):
        response = login(client, email, password)
        assert response.status_code == 401
        assert response.json() == {"error": "Invalid email or password"}


# --- Admin seed errors must not chain the pydantic error, which echoes the password.


def test_weak_admin_password_error_does_not_carry_the_rejected_value(settings: Settings):
    weak = settings.model_copy(update={"admin_email": "admin@example.com", "admin_password": "short"})

    with pytest.raises(ValueError) as caught:
        create_app(weak)

    assert caught.value.__cause__ is None
    assert caught.value.__suppress_context__ is True
    assert "short" not in str(caught.value)


# --- Search: the largest date the API accepts must not overflow.


def test_search_with_the_maximum_end_date_returns_results(client, app, user_headers):
    insert_event(app, "ROCK-1")

    response = client.get("/api/events/search", params={"endDate": "9999-12-31"}, headers=user_headers)

    assert response.status_code == 200
    assert [event["event_code"] for event in response.json()] == ["ROCK-1"]


# --- Money: the snapshot column must hold the largest total the API can accept.


def test_total_price_column_fits_the_largest_possible_booking():
    largest_price = Decimal("99999999.99")  # EventCreate: max_digits=10, decimal_places=2
    largest_ticket_count = 2**31 - 1  # seats are a 32-bit INTEGER column
    largest_total = largest_price * largest_ticket_count

    column_type = Booking.__table__.c.total_price.type
    integer_digits_available = column_type.precision - column_type.scale

    assert len(str(int(largest_total))) <= integer_digits_available


# --- Delete: a booking confirmed after the guard's check must survive the delete.


def test_delete_never_removes_a_booking_confirmed_after_the_guard_ran(
    client, app, admin_headers, user_headers, monkeypatch
):
    event_id = insert_event(app, "ROCK", seats=10)
    booked = client.post(f"/api/events/{event_id}/book", json={"tickets": 1}, headers=user_headers)
    assert booked.status_code == 201

    # Simulate the race: the guard's check ran before the booking committed.
    from app.services import event_service

    real_scalar = event_service.Session.scalar

    def guard_sees_no_bookings(self, statement, *args, **kwargs):
        if "bookings" in str(statement) and "EXISTS" in str(statement).upper():
            return False
        return real_scalar(self, statement, *args, **kwargs)

    monkeypatch.setattr(event_service.Session, "scalar", guard_sees_no_bookings)

    response = client.delete(f"/api/events/{event_id}", headers=admin_headers)

    assert response.status_code == 409
    with app.state.session_factory() as session:
        booking = session.get(Booking, booked.json()["id"])
        assert booking is not None and booking.status == BookingStatus.CONFIRMED
