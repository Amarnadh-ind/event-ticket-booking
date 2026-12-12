from datetime import datetime, time, timedelta, timezone

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.db_types import utc_now
from app.errors import ConflictError
from app.models.event import Event
from app.schemas.event import EventCreate, EventSearchParams


class EventCodeTakenError(ConflictError):
    def __init__(self, event_code: str):
        super().__init__(f"Event code '{event_code}' already exists")


def create_event(db: Session, data: EventCreate) -> Event:
    if db.scalar(select(Event.id).where(Event.event_code == data.event_code)) is not None:
        raise EventCodeTakenError(data.event_code)

    event = Event(**data.model_dump())
    db.add(event)
    try:
        db.commit()
    except IntegrityError as exc:
        # Concurrent create with the same code: the unique index decides.
        db.rollback()
        raise EventCodeTakenError(data.event_code) from exc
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
    if filters.end_date:
        # Half-open upper bound so every moment of endDate is included.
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
