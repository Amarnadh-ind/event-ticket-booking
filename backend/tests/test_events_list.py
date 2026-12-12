"""GET /api/events: upcoming events, soonest first."""

from datetime import timedelta

from tests.factories import insert_event

EVENTS_URL = "/api/events"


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
    insert_event(app, "LATER", starts_in=timedelta(days=20))
    insert_event(app, "SOON", starts_in=timedelta(days=2))
    insert_event(app, "MIDDLE", starts_in=timedelta(days=9))

    response = client.get(EVENTS_URL, headers=user_headers)

    assert response.status_code == 200
    assert codes(response) == ["SOON", "MIDDLE", "LATER"]


def test_list_excludes_events_that_have_already_started(app, client, user_headers):
    insert_event(app, "PAST", starts_in=timedelta(days=-1))
    insert_event(app, "JUST-STARTED", starts_in=timedelta(seconds=-1))
    insert_event(app, "FUTURE", starts_in=timedelta(days=1))

    response = client.get(EVENTS_URL, headers=user_headers)

    assert codes(response) == ["FUTURE"]


def test_list_keeps_sold_out_events_so_the_ui_can_show_them(app, client, user_headers):
    insert_event(app, "SOLD-OUT", starts_in=timedelta(days=3), seats=0)

    response = client.get(EVENTS_URL, headers=user_headers)

    assert codes(response) == ["SOLD-OUT"]
    assert response.json()[0]["seats_available"] == 0


def test_list_items_have_the_public_event_shape(app, client, user_headers):
    insert_event(app, "SHAPE", starts_in=timedelta(days=5))

    event = client.get(EVENTS_URL, headers=user_headers).json()[0]

    assert set(event) == {
        "id", "event_code", "name", "venue", "category",
        "date_time", "price", "seats_available", "created_at",
    }
    assert event["price"] == 499.0
