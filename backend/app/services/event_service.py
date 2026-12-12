from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.db_types import utc_now
from app.errors import ConflictError
from app.models.event import Event
from app.schemas.event import EventCreate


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
    # "Upcoming" means not yet started: an event at exactly now has begun.
    statement = select(Event).where(Event.date_time > utc_now()).order_by(Event.date_time, Event.id)
    return list(db.scalars(statement))
