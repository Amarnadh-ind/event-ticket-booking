from sqlalchemy import select, update
from sqlalchemy.orm import Session

from app.db_types import utc_now
from app.errors import AppError
from app.models.booking import Booking, BookingStatus
from app.models.event import Event
from app.models.user import User
from app.services.event_service import get_event


class BookingRejectedError(AppError):
    """A well-formed request that the event's current state can't satisfy."""


def book_tickets(db: Session, user: User, event_id: int, tickets: int) -> Booking:
    event = get_event(db, event_id)
    _ensure_bookable(event, tickets)

    # Conditional decrement in one statement: if another booking took the
    # seats since we read them, zero rows change and we refuse instead of
    # overselling. Re-checking the start time here closes the same race for
    # an event that starts between the read and the write.
    reserved = db.execute(
        update(Event)
        .where(
            Event.id == event.id,
            Event.seats_available >= tickets,
            Event.date_time > utc_now(),
        )
        .values(seats_available=Event.seats_available - tickets)
        .execution_options(synchronize_session=False)
    )
    if reserved.rowcount != 1:
        db.rollback()
        db.refresh(event)
        _ensure_bookable(event, tickets)
        raise BookingRejectedError("Event can no longer be booked")  # pragma: no cover

    booking = Booking(
        user_id=user.id,
        event_id=event.id,
        tickets=tickets,
        total_price=event.price * tickets,
        status=BookingStatus.CONFIRMED,
    )
    db.add(booking)
    db.commit()
    db.refresh(event)
    db.refresh(booking)
    return booking


def _ensure_bookable(event: Event, tickets: int) -> None:
    if event.date_time <= utc_now():
        raise BookingRejectedError("Event has already started")
    if event.seats_available == 0:
        raise BookingRejectedError("Event is sold out")
    if tickets > event.seats_available:
        raise BookingRejectedError(f"Only {event.seats_available} seats available")


def list_bookings_for_user(db: Session, user: User) -> list[Booking]:
    # Full history, cancelled and past included; id breaks booked_at ties so
    # two bookings in the same instant still come back newest first.
    statement = (
        select(Booking)
        .where(Booking.user_id == user.id)
        .order_by(Booking.booked_at.desc(), Booking.id.desc())
    )
    return list(db.scalars(statement))
