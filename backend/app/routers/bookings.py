from fastapi import APIRouter, status

from app.auth import CurrentUser
from app.dependencies import DbSession
from app.schemas.booking import BookingCreate, BookingPublic
from app.services import booking_service

router = APIRouter(tags=["bookings"])


@router.post(
    "/api/events/{event_id}/book",
    response_model=BookingPublic,
    status_code=status.HTTP_201_CREATED,
)
def book_event(
    event_id: int, payload: BookingCreate, db: DbSession, user: CurrentUser
) -> BookingPublic:
    return booking_service.book_tickets(db, user, event_id, payload.tickets)


@router.get("/api/bookings/me", response_model=list[BookingPublic])
def my_bookings(db: DbSession, user: CurrentUser) -> list[BookingPublic]:
    return booking_service.list_bookings_for_user(db, user)


@router.post("/api/bookings/{booking_id}/cancel", response_model=BookingPublic)
def cancel_booking(booking_id: int, db: DbSession, user: CurrentUser) -> BookingPublic:
    return booking_service.cancel_booking(db, user, booking_id)
