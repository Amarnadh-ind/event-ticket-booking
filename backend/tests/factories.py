"""Test data builders that write straight to the database.

They bypass the API on purpose so tests can set up states the API forbids,
such as events that have already started.
"""

from datetime import datetime, timedelta, timezone
from decimal import Decimal

from app.models import Event, EventCategory


def insert_event(
    app,
    code: str,
    *,
    starts_in: timedelta = timedelta(days=7),
    name: str | None = None,
    venue: str = "Main Hall",
    category: EventCategory = EventCategory.CONFERENCE,
    price: str = "499.00",
    seats: int = 100,
) -> int:
    with app.state.session_factory() as session:
        event = Event(
            event_code=code,
            name=name or f"Event {code}",
            venue=venue,
            category=category,
            date_time=datetime.now(timezone.utc) + starts_in,
            price=Decimal(price),
            seats_available=seats,
        )
        session.add(event)
        session.commit()
        return event.id
