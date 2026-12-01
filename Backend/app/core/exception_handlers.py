"""Every error leaves the API in the same shape: {"error": {"code", "message"}}."""

import logging
from http import HTTPStatus

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException

from app.core.exceptions import AppError

logger = logging.getLogger(__name__)


def error_response(
    status_code: int,
    code: str,
    message: str,
    details: list[dict[str, str]] | None = None,
    headers: dict[str, str] | None = None,
) -> JSONResponse:
    error: dict[str, object] = {"code": code, "message": message}
    if details:
        error["details"] = details
    return JSONResponse(status_code=status_code, content={"error": error}, headers=headers)


async def handle_app_error(request: Request, error: AppError) -> JSONResponse:
    headers = {"WWW-Authenticate": "Bearer"} if error.status_code == 401 else None
    return error_response(error.status_code, error.code, error.message, headers=headers)


async def handle_validation_error(request: Request, error: RequestValidationError) -> JSONResponse:
    # user er pathano value ferot dei na, karon password thakte pare
    details = [
        {"field": ".".join(str(part) for part in item["loc"]), "message": item["msg"]}
        for item in error.errors()
    ]
    return error_response(422, "VALIDATION_ERROR", "The request data is invalid", details)


async def handle_http_error(request: Request, error: HTTPException) -> JSONResponse:
    # covers errors raised by FastAPI itself, for example unknown route or wrong method
    status = HTTPStatus(error.status_code)
    return error_response(error.status_code, status.name, str(error.detail))


async def handle_unexpected_error(request: Request, error: Exception) -> JSONResponse:
    logger.error("Unhandled error on %s %s", request.method, request.url.path, exc_info=error)
    return error_response(500, "INTERNAL_ERROR", "Something went wrong")


def register_exception_handlers(app: FastAPI) -> None:
    app.exception_handler(AppError)(handle_app_error)
    app.exception_handler(RequestValidationError)(handle_validation_error)
    app.exception_handler(HTTPException)(handle_http_error)
    app.exception_handler(Exception)(handle_unexpected_error)
