"""POST /api/events/{id}/add-seats (admin only)"""

from datetime import timedelta

import pytest

from tests.factories import insert_event


def add_seats_url(event_id) -> str:
    return f"/api/events/{event_id}/add-seats"


def seats_left(app, event_id) -> int:
    from app.models import Event

    with app.state.session_factory() as session:
        return session.get(Event, event_id).seats_available


@pytest.fixture
def event_id(app) -> int:
    return insert_event(app, "ROCK", seats=10)


def test_admin_adds_seats_and_gets_the_updated_event(client, admin_headers, event_id):
    response = client.post(add_seats_url(event_id), json={"seats": 50}, headers=admin_headers)

    assert response.status_code == 200
    body = response.json()
    assert body["id"] == event_id
    assert body["seats_available"] == 60


def test_added_seats_are_persisted(app, client, admin_headers, event_id):
    client.post(add_seats_url(event_id), json={"seats": 5}, headers=admin_headers)

    assert seats_left(app, event_id) == 15


def test_adding_seats_is_cumulative_on_top_of_bookings(app, client, admin_headers, user_headers, event_id):
    client.post(f"/api/events/{event_id}/book", json={"tickets": 4}, headers=user_headers)

    client.post(add_seats_url(event_id), json={"seats": 3}, headers=admin_headers)

    assert seats_left(app, event_id) == 9


def test_adding_seats_reopens_a_sold_out_event(app, client, admin_headers, user_headers):
    sold_out = insert_event(app, "SOLD", seats=0)

    client.post(add_seats_url(sold_out), json={"seats": 2}, headers=admin_headers)
    response = client.post(f"/api/events/{sold_out}/book", json={"tickets": 2}, headers=user_headers)

    assert response.status_code == 201


@pytest.mark.parametrize(
    "payload",
    [{"seats": 0}, {"seats": -5}, {"seats": 2.5}, {"seats": "10"}, {"seats": True}, {"seats": None}, {}],
    ids=["zero", "negative", "fraction", "string", "boolean", "null", "missing"],
)
def test_invalid_seat_counts_are_400_and_seats_are_unchanged(app, client, admin_headers, event_id, payload):
    response = client.post(add_seats_url(event_id), json=payload, headers=admin_headers)

    assert response.status_code == 400
    assert "seats" in response.json()["error"].lower()
    assert seats_left(app, event_id) == 10


def test_seats_cannot_be_added_to_an_event_that_has_started(app, client, admin_headers):
    started = insert_event(app, "PAST", starts_in=timedelta(hours=-1), seats=3)

    response = client.post(add_seats_url(started), json={"seats": 5}, headers=admin_headers)

    assert response.status_code == 400
    assert response.json() == {"error": "Event has already started"}
    assert seats_left(app, started) == 3


def test_add_seats_to_unknown_event_is_404(client, admin_headers):
    response = client.post(add_seats_url(9999), json={"seats": 5}, headers=admin_headers)

    assert response.status_code == 404
    assert response.json() == {"error": "Event not found"}


def test_add_seats_requires_admin(app, client, user_headers, event_id):
    response = client.post(add_seats_url(event_id), json={"seats": 5}, headers=user_headers)

    assert response.status_code == 403
    assert seats_left(app, event_id) == 10


def test_add_seats_requires_authentication(client, event_id):
    assert client.post(add_seats_url(event_id), json={"seats": 5}).status_code == 401
