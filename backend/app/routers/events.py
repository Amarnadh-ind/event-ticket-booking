from typing import Annotated

from fastapi import APIRouter, Query, Response, status

from app.auth import AdminUser, CurrentUser
from app.dependencies import DbSession
from app.schemas.event import (
    AddSeatsRequest,
    EventCreate,
    EventPublic,
    EventSearchParams,
    EventUpdate,
)
from app.services import event_service

router = APIRouter(prefix="/api/events", tags=["events"])


@router.post("", response_model=EventPublic, status_code=status.HTTP_201_CREATED)
def create_event(payload: EventCreate, db: DbSession, _admin: AdminUser) -> EventPublic:
    return event_service.create_event(db, payload)


@router.get("", response_model=list[EventPublic])
def list_events(db: DbSession, _user: CurrentUser) -> list[EventPublic]:
    return event_service.list_upcoming_events(db)


@router.get("/search", response_model=list[EventPublic])
def search_events(
    filters: Annotated[EventSearchParams, Query()], db: DbSession, _user: CurrentUser
) -> list[EventPublic]:
    return event_service.search_upcoming_events(db, filters)


# Declared after /search so the literal path is matched before {event_id}.
@router.put("/{event_id}", response_model=EventPublic)
def update_event(
    event_id: int, payload: EventUpdate, db: DbSession, _admin: AdminUser
) -> EventPublic:
    return event_service.update_event(db, event_id, payload)


@router.delete("/{event_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_event(event_id: int, db: DbSession, _admin: AdminUser) -> Response:
    event_service.delete_event(db, event_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.post("/{event_id}/add-seats", response_model=EventPublic)
def add_seats(
    event_id: int, payload: AddSeatsRequest, db: DbSession, _admin: AdminUser
) -> EventPublic:
    return event_service.add_seats(db, event_id, payload.seats)
