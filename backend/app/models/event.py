from datetime import datetime
from decimal import Decimal
import enum

from sqlalchemy import CheckConstraint, Enum, Integer, Numeric, String
from sqlalchemy.orm import Mapped, mapped_column

from app.database import Base
from app.db_types import UTCDateTime, utc_now


# (str, enum.Enum) rather than StrEnum, which only exists on Python 3.11+.
class EventCategory(str, enum.Enum):
    CONCERT = "concert"
    CONFERENCE = "conference"
    SPORTS = "sports"
    THEATRE = "theatre"
    OTHER = "other"


class Event(Base):
    __tablename__ = "events"
    __table_args__ = (
        # Last line of defence if a code path ever bypasses the service rules.
        CheckConstraint("seats_available >= 0", name="ck_events_seats_non_negative"),
        CheckConstraint("price >= 0", name="ck_events_price_non_negative"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    # Normalised to uppercase by the schema, so the unique index is case-insensitive.
    event_code: Mapped[str] = mapped_column(String(20), unique=True, index=True, nullable=False)
    name: Mapped[str] = mapped_column(String(200), nullable=False)
    venue: Mapped[str] = mapped_column(String(200), nullable=False)
    category: Mapped[EventCategory] = mapped_column(
        Enum(EventCategory, native_enum=False, values_callable=lambda cats: [c.value for c in cats]),
        nullable=False,
    )
    date_time: Mapped[datetime] = mapped_column(UTCDateTime(), nullable=False, index=True)
    # Numeric, not float: money must not pick up binary rounding errors.
    price: Mapped[Decimal] = mapped_column(Numeric(10, 2), nullable=False)
    seats_available: Mapped[int] = mapped_column(Integer, nullable=False)
    created_at: Mapped[datetime] = mapped_column(UTCDateTime(), nullable=False, default=utc_now)
