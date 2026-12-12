import re
from datetime import datetime, timezone
from decimal import Decimal
from typing import Annotated

from pydantic import BaseModel, ConfigDict, Field, PlainSerializer, field_validator

from app.models.event import EventCategory

EVENT_CODE_PATTERN = re.compile(r"^[A-Z0-9-]{3,20}$")

# Money is Decimal internally but sent as a JSON number, which is what the
# frontend expects; two decimal places keeps the float round-trip exact enough.
Money = Annotated[Decimal, PlainSerializer(lambda value: float(value), return_type=float)]


class EventCreate(BaseModel):
    event_code: str
    name: str
    venue: str
    category: EventCategory
    date_time: datetime
    price: Decimal = Field(ge=0, max_digits=10, decimal_places=2)
    seats_available: int = Field(ge=0)

    @field_validator("event_code")
    @classmethod
    def normalise_event_code(cls, value: str) -> str:
        value = value.strip().upper()
        if not EVENT_CODE_PATTERN.fullmatch(value):
            raise ValueError("Event code must be 3-20 letters, digits or hyphens")
        return value

    @field_validator("name", "venue")
    @classmethod
    def must_not_be_blank(cls, value: str, info) -> str:
        value = value.strip()
        if not value:
            raise ValueError(f"{info.field_name.capitalize()} must not be blank")
        return value

    @field_validator("date_time")
    @classmethod
    def must_be_future_utc(cls, value: datetime) -> datetime:
        # A naive time is ambiguous (whose local time?), so refuse to guess.
        if value.tzinfo is None or value.utcoffset() is None:
            raise ValueError("date_time must include a timezone offset, e.g. 2027-01-31T19:30:00Z")
        value = value.astimezone(timezone.utc)
        if value <= datetime.now(timezone.utc):
            raise ValueError("Event date_time must be in the future")
        return value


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
