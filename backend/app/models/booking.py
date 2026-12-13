from datetime import datetime
from decimal import Decimal
import enum

from sqlalchemy import CheckConstraint, Enum, ForeignKey, Integer, Numeric
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base
from app.db_types import UTCDateTime, utc_now
from app.models.event import Event


# (str, enum.Enum) rather than StrEnum, which only exists on Python 3.11+.
class BookingStatus(str, enum.Enum):
    CONFIRMED = "confirmed"
    CANCELLED = "cancelled"


class Booking(Base):
    __tablename__ = "bookings"
    __table_args__ = (CheckConstraint("tickets >= 1", name="ck_bookings_tickets_positive"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), nullable=False, index=True)
    event_id: Mapped[int] = mapped_column(ForeignKey("events.id"), nullable=False, index=True)
    tickets: Mapped[int] = mapped_column(Integer, nullable=False)
    # A snapshot, not a derived value: later price edits must not rewrite
    # what the customer actually paid.
    # Wide enough for the largest price (10 digits) times the largest seat
    # count (32-bit), so no booking the API accepts can overflow it.
    total_price: Mapped[Decimal] = mapped_column(Numeric(20, 2), nullable=False)
    booked_at: Mapped[datetime] = mapped_column(UTCDateTime(), nullable=False, default=utc_now)
    status: Mapped[BookingStatus] = mapped_column(
        Enum(BookingStatus, native_enum=False, values_callable=lambda s: [m.value for m in s]),
        nullable=False,
        default=BookingStatus.CONFIRMED,
    )

    event: Mapped[Event] = relationship(lazy="joined")
