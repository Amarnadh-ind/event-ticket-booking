from fastapi import APIRouter, status

from app.dependencies import AppSettings, DbSession
from app.schemas.user import LoginRequest, TokenResponse, UserCreate, UserPublic
from app.security import create_access_token
from app.services import user_service

router = APIRouter(prefix="/api/auth", tags=["auth"])


@router.post("/register", response_model=UserPublic, status_code=status.HTTP_201_CREATED)
def register(payload: UserCreate, db: DbSession) -> UserPublic:
    return user_service.register_user(db, payload)


@router.post("/login", response_model=TokenResponse)
def login(payload: LoginRequest, db: DbSession, settings: AppSettings) -> TokenResponse:
    user = user_service.authenticate_user(db, payload.email, payload.password)
    token = create_access_token(settings, subject=str(user.id), role=user.role.value)
    return TokenResponse(access_token=token, user=UserPublic.model_validate(user))
