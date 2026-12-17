import logging
from collections.abc import Mapping, Sequence
from http import HTTPStatus

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException

PROBLEM_MEDIA_TYPE = "application/problem+json"
VALIDATION_FAILED_DETAIL = "Validation failed"
PROBLEM_PROPERTIES = {
    "type": {"type": "string"},
    "title": {"type": "string"},
    "status": {"type": "integer"},
    "detail": {"type": "string"},
}
VALIDATION_ERRORS_PROPERTY = {
    "type": "array",
    "items": {
        "type": "object",
        "properties": {"field": {"type": "string"}, "message": {"type": "string"}},
        "required": ["field", "message"],
    },
}
PROBLEM_OPENAPI_CONTENT = {
    PROBLEM_MEDIA_TYPE: {
        "schema": {
            "type": "object",
            "properties": PROBLEM_PROPERTIES,
            "required": [*PROBLEM_PROPERTIES],
        }
    }
}
VALIDATION_PROBLEM_OPENAPI_CONTENT = {
    PROBLEM_MEDIA_TYPE: {
        "schema": {
            "type": "object",
            "properties": {**PROBLEM_PROPERTIES, "errors": VALIDATION_ERRORS_PROPERTY},
            "required": [*PROBLEM_PROPERTIES, "errors"],
        }
    }
}

log = logging.getLogger(__name__)


class DomainError(Exception):
    status = HTTPStatus.BAD_REQUEST


class EntityNotFoundError(DomainError):
    status = HTTPStatus.NOT_FOUND


class ConflictError(DomainError):
    status = HTTPStatus.CONFLICT


class InvalidInputError(DomainError):
    status = HTTPStatus.UNPROCESSABLE_ENTITY

    def __init__(self, messages_by_field: Mapping[str, str]) -> None:
        super().__init__(VALIDATION_FAILED_DETAIL)
        self.messages_by_field = messages_by_field


class ServiceUnavailableError(DomainError):
    status = HTTPStatus.SERVICE_UNAVAILABLE


def problem_response(
    status: int,
    detail: str,
    errors: Sequence[Mapping[str, str]] | None = None,
    headers: Mapping[str, str] | None = None,
) -> JSONResponse:
    body: dict[str, object] = {
        "type": "about:blank",
        "title": HTTPStatus(status).phrase,
        "status": status,
        "detail": detail,
    }

    if errors is not None:
        body["errors"] = errors

    return JSONResponse(body, status_code=status, headers=headers, media_type=PROBLEM_MEDIA_TYPE)


async def handle_domain_error(request: Request, error: Exception) -> JSONResponse:
    assert isinstance(error, DomainError)

    return problem_response(error.status, str(error))


async def handle_invalid_input(request: Request, error: Exception) -> JSONResponse:
    assert isinstance(error, InvalidInputError)

    errors = [
        {"field": field, "message": message} for field, message in error.messages_by_field.items()
    ]

    return problem_response(error.status, str(error), errors=errors)


def _field_name(error_type: str, location: Sequence[str | int]) -> str:
    source, *path = location
    is_malformed_json = error_type == "json_invalid" and all(isinstance(part, int) for part in path)

    if is_malformed_json or not path:
        return str(source)

    return ".".join(str(part) for part in path)


async def handle_validation_error(request: Request, error: Exception) -> JSONResponse:
    assert isinstance(error, RequestValidationError)

    errors = [
        {"field": _field_name(item["type"], item["loc"]), "message": item["msg"]}
        for item in error.errors()
    ]

    return problem_response(
        HTTPStatus.UNPROCESSABLE_ENTITY, VALIDATION_FAILED_DETAIL, errors=errors
    )


async def handle_http_error(request: Request, error: Exception) -> JSONResponse:
    assert isinstance(error, HTTPException)

    return problem_response(error.status_code, error.detail, headers=error.headers)


async def handle_unexpected_error(request: Request, error: Exception) -> JSONResponse:
    log.error("Unhandled error on %s %s", request.method, request.url.path)

    return problem_response(HTTPStatus.INTERNAL_SERVER_ERROR, "Unexpected error")


def register_exception_handlers(app: FastAPI) -> None:
    app.add_exception_handler(DomainError, handle_domain_error)
    app.add_exception_handler(InvalidInputError, handle_invalid_input)
    app.add_exception_handler(RequestValidationError, handle_validation_error)
    app.add_exception_handler(HTTPException, handle_http_error)
    app.add_exception_handler(Exception, handle_unexpected_error)
