"""GET /api/events: upcoming events, soonest first."""

from datetime import datetime, timedelta, timezone
from decimal import Decimal

from app.models import Event, EventCategory

EVENTS_URL = "/api/events"


def insert_event(app, code: str, starts_in: timedelta, seats: int = 100) -> None:
    # Inserted directly because the API (correctly) refuses past-dated events.
    with app.state.session_factory() as session:
        session.add(
            Event(
                event_code=code,
                name=f"Event {code}",
                venue="Main Hall",
                category=EventCategory.CONFERENCE,
                date_time=datetime.now(timezone.utc) + starts_in,
                price=Decimal("499.00"),
                seats_available=seats,
            )
        )
        session.commit()


def codes(response) -> list[str]:
    return [event["event_code"] for event in response.json()]


def test_list_requires_authentication(client):
    response = client.get(EVENTS_URL)

    assert response.status_code == 401


def test_list_is_empty_when_there_are_no_events(client, user_headers):
    response = client.get(EVENTS_URL, headers=user_headers)

    assert response.status_code == 200
    assert response.json() == []


def test_list_returns_upcoming_events_soonest_first(app, client, user_headers):
    insert_event(app, "LATER", timedelta(days=20))
    insert_event(app, "SOON", timedelta(days=2))
    insert_event(app, "MIDDLE", timedelta(days=9))

    response = client.get(EVENTS_URL, headers=user_headers)

    assert response.status_code == 200
    assert codes(response) == ["SOON", "MIDDLE", "LATER"]


def test_list_excludes_events_that_have_already_started(app, client, user_headers):
    insert_event(app, "PAST", timedelta(days=-1))
    insert_event(app, "JUST-STARTED", timedelta(seconds=-1))
    insert_event(app, "FUTURE", timedelta(days=1))

    response = client.get(EVENTS_URL, headers=user_headers)

    assert codes(response) == ["FUTURE"]


def test_list_keeps_sold_out_events_so_the_ui_can_show_them(app, client, user_headers):
    insert_event(app, "SOLD-OUT", timedelta(days=3), seats=0)

    response = client.get(EVENTS_URL, headers=user_headers)

    assert codes(response) == ["SOLD-OUT"]
    assert response.json()[0]["seats_available"] == 0


def test_list_items_have_the_public_event_shape(app, client, user_headers):
    insert_event(app, "SHAPE", timedelta(days=5))

    event = client.get(EVENTS_URL, headers=user_headers).json()[0]

    assert set(event) == {
        "id", "event_code", "name", "venue", "category",
        "date_time", "price", "seats_available", "created_at",
    }
    assert event["price"] == 499.0
