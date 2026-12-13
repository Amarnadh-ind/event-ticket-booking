from datetime import date, datetime, time, timedelta, timezone

from sqlalchemy import delete, exists, select, update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.db_types import utc_now
from app.errors import AppError, ConflictError, NotFoundError
from app.models.booking import Booking, BookingStatus
from app.models.event import Event
from app.schemas.event import EventCreate, EventSearchParams, EventUpdate


class EventCodeTakenError(ConflictError):
    def __init__(self, event_code: str):
        super().__init__(f"Event code '{event_code}' already exists")


class EventNotFoundError(NotFoundError):
    def __init__(self):
        super().__init__("Event not found")


def get_event(db: Session, event_id: int) -> Event:
    event = db.get(Event, event_id)
    if event is None:
        raise EventNotFoundError()
    return event


def _ensure_code_is_free(db: Session, event_code: str, *, exclude_id: int | None = None) -> None:
    statement = select(Event.id).where(Event.event_code == event_code)
    if exclude_id is not None:
        statement = statement.where(Event.id != exclude_id)
    if db.scalar(statement) is not None:
        raise EventCodeTakenError(event_code)


def _commit_or_code_conflict(db: Session, event_code: str) -> None:
    try:
        db.commit()
    except IntegrityError as exc:
        # A concurrent write took the code after our pre-check: the unique
        # index decides, and rollback discards our pending changes.
        db.rollback()
        raise EventCodeTakenError(event_code) from exc


def create_event(db: Session, data: EventCreate) -> Event:
    _ensure_code_is_free(db, data.event_code)
    event = Event(**data.model_dump())
    db.add(event)
    _commit_or_code_conflict(db, data.event_code)
    db.refresh(event)
    return event


def update_event(db: Session, event_id: int, data: EventUpdate) -> Event:
    event = get_event(db, event_id)
    changes = data.model_dump(exclude_unset=True)
    if "event_code" in changes:
        _ensure_code_is_free(db, changes["event_code"], exclude_id=event.id)
    for field, value in changes.items():
        setattr(event, field, value)
    _commit_or_code_conflict(db, event.event_code)
    db.refresh(event)
    return event


class EventHasConfirmedBookingsError(ConflictError):
    def __init__(self):
        super().__init__(
            "Event has confirmed bookings; they must be cancelled before it can be deleted"
        )


def delete_event(db: Session, event_id: int) -> None:
    event = get_event(db, event_id)
    has_confirmed = db.scalar(
        select(
            exists().where(Booking.event_id == event.id, Booking.status == BookingStatus.CONFIRMED)
        )
    )
    if has_confirmed:
        # A confirmed booking is a paid customer record; deleting the event
        # would orphan or destroy it.
        raise EventHasConfirmedBookingsError()

    # Cancelled bookings hold no money and would only dangle, so they go too.
    # Only those: a booking confirmed after the check above must survive,
    # and its foreign key then stops the event delete below.
    db.execute(
        delete(Booking).where(Booking.event_id == event.id, Booking.status == BookingStatus.CANCELLED)
    )
    db.delete(event)
    try:
        db.commit()
    except IntegrityError as exc:
        # A booking landed between our check and the delete; the foreign key
        # stopped it, so report the same conflict instead of a 500.
        db.rollback()
        raise EventHasConfirmedBookingsError() from exc


def add_seats(db: Session, event_id: int, seats: int) -> Event:
    event = get_event(db, event_id)
    if event.date_time <= utc_now():
        raise AppError("Event has already started")

    # Increment in SQL, not in Python: a read-modify-write here could
    # overwrite a booking's decrement that commits in between.
    db.execute(
        update(Event)
        .where(Event.id == event.id)
        .values(seats_available=Event.seats_available + seats)
        .execution_options(synchronize_session=False)
    )
    db.commit()
    db.refresh(event)
    return event


def list_upcoming_events(db: Session) -> list[Event]:
    return search_upcoming_events(db, EventSearchParams())


def search_upcoming_events(db: Session, filters: EventSearchParams) -> list[Event]:
    # "Upcoming" means not yet started: an event at exactly now has begun.
    statement = select(Event).where(Event.date_time > utc_now())

    if filters.name:
        statement = statement.where(Event.name.ilike(_contains(filters.name), escape="\\"))
    if filters.venue:
        statement = statement.where(Event.venue.ilike(_contains(filters.venue), escape="\\"))
    if filters.category:
        statement = statement.where(Event.category == filters.category)
    if filters.start_date:
        statement = statement.where(Event.date_time >= _start_of_utc_day(filters.start_date))
    if filters.end_date and filters.end_date < date.max:
        # Half-open upper bound so every moment of endDate is included.
        # (date.max has no next day, and nothing can be later anyway.)
        next_day = filters.end_date + timedelta(days=1)
        statement = statement.where(Event.date_time < _start_of_utc_day(next_day))
    if filters.min_price is not None:
        statement = statement.where(Event.price >= filters.min_price)
    if filters.max_price is not None:
        statement = statement.where(Event.price <= filters.max_price)

    return list(db.scalars(statement.order_by(Event.date_time, Event.id)))


def _contains(text: str) -> str:
    """LIKE pattern for a literal substring: user-typed % and _ are not wildcards."""
    escaped = text.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")
    return f"%{escaped}%"


def _start_of_utc_day(day) -> datetime:
    return datetime.combine(day, time.min, tzinfo=timezone.utc)
