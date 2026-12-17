import logging
from uuid import uuid4

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException

from tracking_api.middleware import (
    generate_request_id,
    get_request_id,
)


logger = logging.getLogger(__name__)


# Custom Exceptions

#Base Exceptions for business related problems
class DomainError(Exception):
    status_code : int = 500
    code : str = "INTERNAL"

    def __init__(self, message : str) -> None:
        self.message = message
        super().__init__(message)


#When order does not exists
class OrderNotFound(DomainError):
    status_code = 404
    code = "Order Not Found"

    def __init__(self, order_id : str)-> None:
        super().__init__(f"Order {order_id} not found")


#raised when an order operation is not allowed
class InvalidOrderState(DomainError):
    status_code = 409
    code = "Invalid order state"


###
# Request ID Generation
###

#return or generate the identifies for the request
def get_request_idd(request: Request) -> str:

    request_id = getattr(
        request.state,
        "request_id",
        None,
    )

    if not request_id:
        request_id = f"req-{uuid4().hex}"
        request.state.request_id = request_id

    return str(request_id)


# Create a standardized error response

def error_response(
    request: Request,
    status_code: int,
    code: str,
    message: str,
    details: list[dict[str, str]] | None = None,
    headers: dict[str, str] | None = None,
) -> JSONResponse:
    """Return an error using the current request ID."""

    request_id = getattr(
        request.state,
        "request_id",
        get_request_id(),
    )

    if request_id == "-":

        request_id = generate_request_id()

    error = {
        "code": code,
        "message": message,
        "request_id": request_id,
    }

    content: dict[str, object] = {
        "error": error
    }

    if details is not None:

        content["error"] = {
            **error,
            "details": details,
        }

    response_headers = dict(
        headers or {}
    )

    response_headers["X-Request-ID"] = (
        request_id
    )

    return JSONResponse(
        status_code=status_code,
        content=content,
        headers=response_headers,
    )



###
# Domain Exception Handler
###


#Handles business related exceptions
async def domain_error_handler(
        request: Request,
        exc: DomainError,
)-> JSONResponse:
    return error_response(
        request=request,
        status_code= exc.status_code,
        code=exc.code,
        message=exc.message,
    )


###
# HTTP exception handler
###

async def http_error_handler(
    request: Request,
    exc: StarletteHTTPException,
) -> JSONResponse:
    """Handle HTTP exceptions."""

    error_codes = {
        400: "BAD_REQUEST",
        401: "UNAUTHORIZED",
        403: "FORBIDDEN",
        404: "NOT_FOUND",
        405: "METHOD_NOT_ALLOWED",
        409: "CONFLICT",
        429: "RATE_LIMITED",
        500: "INTERNAL",
    }

    code = error_codes.get(
        exc.status_code,
        "HTTP_ERROR",
    )

    message = (
        "Internal server error"
        if exc.status_code == 500
        else str(exc.detail)
    )

    return error_response(
        request=request,
        status_code=exc.status_code,
        code=code,
        message=message,
        headers=exc.headers,
    )

###
# Pydantic request validation
###

async def validation_error_handler(
    request: Request,
    exc: RequestValidationError,
) -> JSONResponse:
    """Handle invalid incoming request data."""

    details: list[dict[str, str]] = []

    for item in exc.errors():

        location = item["loc"]

        # Remove body/query/path prefixes.
        field = ".".join(
            str(part)
            for part in location[1:]
        )

        if not field:
            field = str(location[0]) if location else "body"

        details.append(
            {
                "field": field,
                "issue": item["msg"],
            }
        )

    return error_response(
        request=request,
        status_code=422,
        code="VALIDATION_ERROR",
        message="Request validation failed",
        details=details,
    )

###
# unexpected exception handler
###

async def unexpected_error_handler(
    request: Request,
    exc: Exception,
) -> JSONResponse:
    """Handle unexpected backend exceptions."""

    request_id = get_request_id(request)

    logger.error(
        "Unexpected exception. request_id=%s",
        request_id,
        exc_info=exc,
    )

    return error_response(
        request=request,
        status_code=500,
        code="INTERNAL",
        message="Internal server error",
    )


###
# Register all handlers
###

def register_exception_handlers(app: FastAPI) -> None:
    """Register centralized exception handlers."""

    app.add_exception_handler(
        DomainError,
        domain_error_handler,
    )

    app.add_exception_handler(
        StarletteHTTPException,
        http_error_handler,
    )

    app.add_exception_handler(
        RequestValidationError,
        validation_error_handler,
    )

    app.add_exception_handler(
        Exception,
        unexpected_error_handler,
    )
