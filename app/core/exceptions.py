"""Domain exceptions and centralized JSON error handlers."""

import logging
from typing import Any

from fastapi import FastAPI, Request, status
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException

from app.core.logging import request_id_ctx
from app.core.middleware import REQUEST_ID_HEADER

logger = logging.getLogger("app.errors")


class AppError(Exception):
    """Base domain exception mapped to a consistent JSON error response."""

    def __init__(self, status_code: int, detail: str) -> None:
        super().__init__(detail)
        self.status_code = status_code
        self.detail = detail


class BadRequestError(AppError):
    """Raised on domain rule conflicts or invalid requests (HTTP 400)."""

    def __init__(self, detail: str) -> None:
        super().__init__(status_code=status.HTTP_400_BAD_REQUEST, detail=detail)


class NotFoundError(AppError):
    """Raised when a requested resource does not exist (HTTP 404)."""

    def __init__(self, detail: str) -> None:
        super().__init__(status_code=status.HTTP_404_NOT_FOUND, detail=detail)


class DomainValidationError(AppError):
    """Raised when domain-level validation fails (HTTP 422)."""

    def __init__(self, detail: str) -> None:
        super().__init__(status_code=status.HTTP_422_UNPROCESSABLE_CONTENT, detail=detail)


def _error_response(request: Request, status_code: int, detail: str) -> JSONResponse:
    req_id = getattr(request.state, "request_id", None) or request_id_ctx.get()
    headers = {REQUEST_ID_HEADER: req_id} if req_id and req_id != "-" else {}
    return JSONResponse(status_code=status_code, content={"detail": detail}, headers=headers)


def _format_validation_errors(exc: RequestValidationError) -> str:
    parts: list[str] = []
    for err in exc.errors():
        loc_items = [str(item) for item in err.get("loc", ()) if item not in ("body",)]
        field = ".".join(loc_items) if loc_items else "request"
        msg = str(err.get("msg", "Invalid value"))
        parts.append(f"{field}: {msg}")
    return "; ".join(parts) if parts else "Request validation failed."


def register_exception_handlers(app: FastAPI) -> None:
    """Register centralized handlers emitting consistent {'detail': '...'} payloads."""

    @app.exception_handler(AppError)
    async def handle_app_error(request: Request, exc: AppError) -> JSONResponse:
        return _error_response(request, exc.status_code, exc.detail)

    @app.exception_handler(StarletteHTTPException)
    async def handle_http_exception(request: Request, exc: StarletteHTTPException) -> JSONResponse:
        detail: Any = exc.detail
        message = detail if isinstance(detail, str) else str(detail)
        return _error_response(request, exc.status_code, message)

    @app.exception_handler(RequestValidationError)
    async def handle_validation_error(
        request: Request,
        exc: RequestValidationError,
    ) -> JSONResponse:
        return _error_response(
            request,
            status.HTTP_422_UNPROCESSABLE_CONTENT,
            _format_validation_errors(exc),
        )

    @app.exception_handler(Exception)
    async def handle_unexpected_error(request: Request, exc: Exception) -> JSONResponse:
        logger.exception("unhandled_exception", exc_info=exc)
        return _error_response(
            request,
            status.HTTP_500_INTERNAL_SERVER_ERROR,
            "An unexpected internal error occurred.",
        )
