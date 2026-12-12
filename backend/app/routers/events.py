from typing import Annotated

from fastapi import APIRouter, Query, status

from app.auth import AdminUser, CurrentUser
from app.dependencies import DbSession
from app.schemas.event import EventCreate, EventPublic, EventSearchParams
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
