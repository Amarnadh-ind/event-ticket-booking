from datetime import datetime
from typing import Annotated

from pydantic import BaseModel, ConfigDict, Field, StrictInt

from app.models.booking import BookingStatus
from app.schemas.event import EventPublic, Money


class BookingCreate(BaseModel):
    # StrictInt: "2", 2.5 and true are all rejected rather than coerced, so
    # the client's intent is never guessed at when money is involved.
    tickets: Annotated[StrictInt, Field(ge=1)]


class BookingPublic(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    user_id: int
    event_id: int
    tickets: int
    total_price: Money
    booked_at: datetime
    status: BookingStatus
    event: EventPublic
