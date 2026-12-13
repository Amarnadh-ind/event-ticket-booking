"""Domain errors and the handlers that render every error as {"error": "..."}."""

from fastapi import FastAPI, Request, status
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException


class AppError(Exception):
    """Base for expected, client-facing failures raised by the service layer.

    Services raise these instead of HTTPException so business logic stays
    independent of the web framework; the mapping to a status code lives here.
    """

    status_code = status.HTTP_400_BAD_REQUEST

    def __init__(self, message: str):
        super().__init__(message)
        self.message = message


class UnauthorizedError(AppError):
    status_code = status.HTTP_401_UNAUTHORIZED


class ForbiddenError(AppError):
    status_code = status.HTTP_403_FORBIDDEN


class NotFoundError(AppError):
    status_code = status.HTTP_404_NOT_FOUND


class ConflictError(AppError):
    status_code = status.HTTP_409_CONFLICT


def _error_response(status_code: int, message: str, headers=None) -> JSONResponse:
    return JSONResponse(status_code=status_code, content={"error": message}, headers=headers)


def _describe_validation_error(error: dict) -> str:
    message = error.get("msg", "Invalid value")
    # Our own validators raise ValueError with a human-ready sentence;
    # pydantic prefixes it, so strip that and use the sentence as-is.
    if error.get("type") == "value_error":
        return message.removeprefix("Value error, ")
    # Drop the request-part prefix ("body", "query", ...) so the client sees the
    # field name it actually sent, e.g. "minPrice" rather than "query.minPrice".
    location = error.get("loc", ())[1:]
    field = ".".join(str(part) for part in location)
    return f"{field}: {message}" if field else message


def register_error_handlers(app: FastAPI) -> None:
    @app.exception_handler(AppError)
    async def handle_app_error(_request: Request, exc: AppError):
        # RFC 6750: a 401 on a bearer-protected resource advertises the scheme.
        headers = {"WWW-Authenticate": "Bearer"} if exc.status_code == 401 else None
        return _error_response(exc.status_code, exc.message, headers)

    @app.exception_handler(StarletteHTTPException)
    async def handle_http_error(_request: Request, exc: StarletteHTTPException):
        return _error_response(exc.status_code, str(exc.detail), getattr(exc, "headers", None))

    @app.exception_handler(RequestValidationError)
    async def handle_validation_error(_request: Request, exc: RequestValidationError):
        # The spec reserves 400 for bad input; FastAPI's default would be 422.
        message = "; ".join(_describe_validation_error(e) for e in exc.errors())
        return _error_response(status.HTTP_400_BAD_REQUEST, message or "Invalid request")
