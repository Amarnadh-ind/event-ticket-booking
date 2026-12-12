"""GET /api/events/search: optional, combinable filters over upcoming events."""

from datetime import datetime, timedelta, timezone

import pytest

from app.models import EventCategory
from tests.factories import insert_event

SEARCH_URL = "/api/events/search"


def search(client, headers, **params):
    return client.get(SEARCH_URL, params=params, headers=headers)


def codes(response) -> list[str]:
    assert response.status_code == 200, response.text
    return [event["event_code"] for event in response.json()]


def day_offset(days: int) -> str:
    return (datetime.now(timezone.utc) + timedelta(days=days)).date().isoformat()


@pytest.fixture
def catalogue(app):
    insert_event(app, "ROCK", name="Rock Night", venue="Hyderabad Arena",
                 category=EventCategory.CONCERT, price="1500.00", starts_in=timedelta(days=5))
    insert_event(app, "JAZZ", name="Jazz Evening", venue="Bengaluru Hall",
                 category=EventCategory.CONCERT, price="800.00", starts_in=timedelta(days=12))
    insert_event(app, "PYCON", name="PyCon India", venue="Hyderabad Convention Centre",
                 category=EventCategory.CONFERENCE, price="3000.00", starts_in=timedelta(days=20))
    insert_event(app, "IPL", name="IPL Final", venue="Chennai Stadium",
                 category=EventCategory.SPORTS, price="2500.00", starts_in=timedelta(days=40))
    insert_event(app, "OLD-ROCK", name="Rock Night Past", venue="Hyderabad Arena",
                 category=EventCategory.CONCERT, price="1500.00", starts_in=timedelta(days=-3))


def test_search_requires_authentication(client):
    assert client.get(SEARCH_URL).status_code == 401


def test_search_without_filters_returns_all_upcoming_soonest_first(client, user_headers, catalogue):
    assert codes(search(client, user_headers)) == ["ROCK", "JAZZ", "PYCON", "IPL"]


def test_search_by_name_is_case_insensitive_substring(client, user_headers, catalogue):
    assert codes(search(client, user_headers, name="rOcK")) == ["ROCK"]


def test_search_by_venue_is_case_insensitive_substring(client, user_headers, catalogue):
    assert codes(search(client, user_headers, venue="hyderabad")) == ["ROCK", "PYCON"]


def test_search_by_category(client, user_headers, catalogue):
    assert codes(search(client, user_headers, category="concert")) == ["ROCK", "JAZZ"]


def test_search_by_start_date_is_inclusive(client, user_headers, catalogue):
    assert codes(search(client, user_headers, startDate=day_offset(12))) == ["JAZZ", "PYCON", "IPL"]


def test_search_by_end_date_includes_the_whole_day(client, user_headers, catalogue):
    assert codes(search(client, user_headers, endDate=day_offset(12))) == ["ROCK", "JAZZ"]


def test_search_by_price_range_is_inclusive(client, user_headers, catalogue):
    response = search(client, user_headers, minPrice="800", maxPrice="2500")

    assert codes(response) == ["ROCK", "JAZZ", "IPL"]


def test_search_combines_filters_with_and(client, user_headers, catalogue):
    response = search(client, user_headers, category="concert", venue="hyderabad", maxPrice="2000")

    assert codes(response) == ["ROCK"]


def test_search_never_returns_events_that_have_started(client, user_headers, catalogue):
    assert "OLD-ROCK" not in codes(search(client, user_headers, name="rock night"))


def test_search_with_no_matches_returns_empty_list(client, user_headers, catalogue):
    assert codes(search(client, user_headers, name="opera")) == []


def test_search_treats_like_wildcards_literally(client, user_headers, catalogue):
    # "%" and "_" must not turn into SQL wildcards that match everything.
    assert codes(search(client, user_headers, name="%")) == []
    assert codes(search(client, user_headers, name="_")) == []


def test_search_ignores_blank_text_filters(client, user_headers, catalogue):
    assert codes(search(client, user_headers, name="  ", venue="")) == ["ROCK", "JAZZ", "PYCON", "IPL"]


@pytest.mark.parametrize(
    "params, expected_fragment",
    [
        ({"category": "opera"}, "category"),
        ({"minPrice": "-1"}, "minprice"),
        ({"maxPrice": "cheap"}, "maxprice"),
        ({"startDate": "31-12-2027"}, "startdate"),
        ({"minPrice": "3000", "maxPrice": "100"}, "minprice"),
        ({"startDate": "2027-02-01", "endDate": "2027-01-01"}, "startdate"),
    ],
)
def test_search_rejects_invalid_filters_with_400(client, user_headers, params, expected_fragment):
    response = search(client, user_headers, **params)

    assert response.status_code == 400
    assert expected_fragment in response.json()["error"].lower()
