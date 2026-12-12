import re
from datetime import date, datetime, timezone
from decimal import Decimal
from typing import Annotated

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    PlainSerializer,
    StrictInt,
    field_validator,
    model_validator,
)

from app.models.event import EventCategory

EVENT_CODE_PATTERN = re.compile(r"^[A-Z0-9-]{3,20}$")
MAX_TEXT_LENGTH = 200  # matches the String(200) columns on Event

# Money is Decimal internally but sent as a JSON number, which is what the
# frontend expects; two decimal places keeps the float round-trip exact enough.
Money = Annotated[Decimal, PlainSerializer(lambda value: float(value), return_type=float)]


class _EventFieldRules(BaseModel):
    """Validation shared by create and update, so both normalise identically.

    Validators only run on fields that are present, which is what lets the
    update schema reuse them for a partial payload.
    """

    @field_validator("event_code", check_fields=False)
    @classmethod
    def normalise_event_code(cls, value: str) -> str:
        value = value.strip().upper()
        if not EVENT_CODE_PATTERN.fullmatch(value):
            raise ValueError("Event code must be 3-20 letters, digits or hyphens")
        return value

    @field_validator("name", "venue", check_fields=False)
    @classmethod
    def must_not_be_blank(cls, value: str, info) -> str:
        value = value.strip()
        label = info.field_name.capitalize()
        if not value:
            raise ValueError(f"{label} must not be blank")
        if len(value) > MAX_TEXT_LENGTH:
            raise ValueError(f"{label} must be at most {MAX_TEXT_LENGTH} characters")
        return value

    @field_validator("date_time", check_fields=False)
    @classmethod
    def must_be_future_utc(cls, value: datetime) -> datetime:
        # A naive time is ambiguous (whose local time?), so refuse to guess.
        if value.tzinfo is None or value.utcoffset() is None:
            raise ValueError("date_time must include a timezone offset, e.g. 2027-01-31T19:30:00Z")
        value = value.astimezone(timezone.utc)
        if value <= datetime.now(timezone.utc):
            raise ValueError("Event date_time must be in the future")
        return value


class EventCreate(_EventFieldRules):
    event_code: str
    name: str
    venue: str
    category: EventCategory
    date_time: datetime
    price: Decimal = Field(ge=0, max_digits=10, decimal_places=2)
    seats_available: int = Field(ge=0)


class EventUpdate(_EventFieldRules):
    """Partial update: omitted fields keep their current value."""

    event_code: str | None = None
    name: str | None = None
    venue: str | None = None
    category: EventCategory | None = None
    date_time: datetime | None = None
    price: Decimal | None = Field(default=None, ge=0, max_digits=10, decimal_places=2)

    @model_validator(mode="before")
    @classmethod
    def check_payload_shape(cls, data):
        if not isinstance(data, dict):
            return data
        if "seats_available" in data:
            # Seats move only via bookings and add-seats; letting an edit form
            # write them would overwrite seats sold since the form was opened.
            raise ValueError(
                "seats_available can't be changed here; use POST /api/events/{id}/add-seats"
            )
        # "None" can't mean "leave unchanged" (that's what omitting is for) and
        # every column is NOT NULL, so an explicit null is always a mistake.
        null_fields = sorted(key for key, value in data.items() if value is None)
        if null_fields:
            raise ValueError(f"{', '.join(null_fields)} must not be null")
        if not data:
            raise ValueError("Provide at least one field to update")
        return data


class AddSeatsRequest(BaseModel):
    # Strict for the same reason as ticket counts: never coerce "10" or true.
    seats: Annotated[StrictInt, Field(ge=1)]


class EventPublic(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    event_code: str
    name: str
    venue: str
    category: EventCategory
    date_time: datetime
    price: Money
    seats_available: int
    created_at: datetime


class EventSearchParams(BaseModel):
    """Query-string filters for GET /api/events/search; every field is optional."""

    # camelCase aliases match the public API contract; Python stays snake_case.
    model_config = ConfigDict(populate_by_name=True, extra="ignore")

    name: str | None = None
    venue: str | None = None
    category: EventCategory | None = None
    start_date: date | None = Field(default=None, alias="startDate")
    end_date: date | None = Field(default=None, alias="endDate")
    min_price: Decimal | None = Field(default=None, alias="minPrice", ge=0)
    max_price: Decimal | None = Field(default=None, alias="maxPrice", ge=0)

    @field_validator("name", "venue")
    @classmethod
    def blank_means_no_filter(cls, value: str | None) -> str | None:
        # An empty search box should not filter anything out.
        if value is None:
            return None
        return value.strip() or None

    @model_validator(mode="after")
    def ranges_must_be_ordered(self) -> "EventSearchParams":
        if self.min_price is not None and self.max_price is not None and self.min_price > self.max_price:
            raise ValueError("minPrice must not be greater than maxPrice")
        if self.start_date and self.end_date and self.start_date > self.end_date:
            raise ValueError("startDate must not be after endDate")
        return self
