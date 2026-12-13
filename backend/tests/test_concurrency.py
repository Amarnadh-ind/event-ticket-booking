"""Regression tests: concurrent requests must never oversell or double-release.

Written after the atomic UPDATEs in booking_service, to pin down behaviour
that the single-threaded tests cannot reach. Each worker uses its own
session, as concurrent HTTP requests would.
"""

import threading
from concurrent.futures import ThreadPoolExecutor

from app.errors import AppError
from app.models import Booking, BookingStatus, Event, User, UserRole
from app.services import booking_service
from tests.factories import insert_event

WORKERS = 12


def make_user(app, email: str) -> User:
    with app.state.session_factory() as session:
        user = User(name="Racer", email=email, password_hash="x", role=UserRole.USER)
        session.add(user)
        session.commit()
        return user


def run_concurrently(app, action) -> list[str]:
    """Release all workers at once and record 'ok' or the error message for each."""
    barrier = threading.Barrier(WORKERS)

    def worker(_):
        with app.state.session_factory() as session:
            barrier.wait()
            try:
                action(session)
                return "ok"
            except AppError as exc:
                return exc.message

    with ThreadPoolExecutor(max_workers=WORKERS) as pool:
        return list(pool.map(worker, range(WORKERS)))


def test_concurrent_bookings_never_oversell(app):
    event_id = insert_event(app, "HOT", seats=5)
    user = make_user(app, "racer@example.com")

    outcomes = run_concurrently(
        app, lambda session: booking_service.book_tickets(session, user, event_id, 1)
    )

    assert outcomes.count("ok") == 5
    with app.state.session_factory() as session:
        assert session.get(Event, event_id).seats_available == 0
        assert session.query(Booking).filter_by(event_id=event_id).count() == 5


def test_concurrent_cancels_release_seats_exactly_once(app):
    event_id = insert_event(app, "HOT", seats=10)
    user = make_user(app, "racer@example.com")
    with app.state.session_factory() as session:
        booking_id = booking_service.book_tickets(session, user, event_id, 4).id

    outcomes = run_concurrently(
        app, lambda session: booking_service.cancel_booking(session, user, booking_id)
    )

    assert outcomes.count("ok") == 1
    assert set(outcomes) - {"ok"} == {"Booking is already cancelled"}
    with app.state.session_factory() as session:
        assert session.get(Event, event_id).seats_available == 10
        assert session.get(Booking, booking_id).status is BookingStatus.CANCELLED
