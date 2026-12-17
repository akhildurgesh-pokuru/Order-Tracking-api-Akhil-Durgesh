
# This file is responsible for creating request id, request context, logging and response timing


import logging
import re
import time

from contextvars import ContextVar
from uuid import uuid4

from starlette.datastructures import Headers, MutableHeaders
from starlette.responses import JSONResponse
from starlette.types import ASGIApp, Message, Receive, Scope, Send


# Store the request ID in the current execution context

request_id_var: ContextVar[str] = ContextVar(
    "request_id",
    default="-",
)


# Retrieve the current request ID

def get_request_id() -> str:
    """Return the current request ID."""

    return request_id_var.get()


# Generate a new request ID

def generate_request_id() -> str:
    """Generate a unique request ID."""

    return f"req-{uuid4().hex}"


# Add the request ID to application log records

class RequestIDFilter(logging.Filter):

    def filter(
        self,
        record: logging.LogRecord,
    ) -> bool:

        record.request_id = get_request_id()

        return True


# Configure application logging

def configure_logging() -> None:
    """Configure application logs with request IDs."""

    handler = logging.StreamHandler()

    handler.addFilter(
        RequestIDFilter()
    )

    formatter = logging.Formatter(
        fmt=(
            "%(asctime)s "
            "%(levelname)s "
            "%(request_id)s "
            "%(message)s"
        ),
        datefmt="%Y-%m-%d %H:%M:%S",
    )

    handler.setFormatter(formatter)

    root_logger = logging.getLogger()

    root_logger.handlers.clear()

    root_logger.addHandler(handler)

    root_logger.setLevel(logging.INFO)

    # Avoid unnecessary HTTPX request logs

    logging.getLogger("httpx").setLevel(
        logging.WARNING
    )


# Create the middleware logger

logger = logging.getLogger(__name__)


# Request ID and processing-time middleware

class RequestContextMiddleware:

    def __init__(
        self,
        app: ASGIApp,
    ) -> None:

        self.app = app


    async def __call__(
        self,
        scope: Scope,
        receive: Receive,
        send: Send,
    ) -> None:

        # Only process HTTP requests

        if scope["type"] != "http":

            await self.app(
                scope,
                receive,
                send,
            )

            return

        # Read incoming request headers

        headers = Headers(scope=scope)

        incoming_id = headers.get(
            "X-Request-ID"
        )

        # Accept a valid request ID or generate a new one

        if incoming_id and re.fullmatch(
            r"[A-Za-z0-9._-]{1,128}",
            incoming_id,
        ):

            request_id = incoming_id

        else:

            request_id = generate_request_id()

        # Store the request ID in context

        token = request_id_var.set(
            request_id
        )

        # Store request ID in request.state

        scope.setdefault(
            "state", {}
        )["request_id"] = request_id

        # Start measuring request processing time

        start = time.perf_counter()

        response_started = False

        # Intercept the outgoing HTTP response

        async def send_with_headers(
            message: Message,
        ) -> None:

            nonlocal response_started

            if message["type"] == "http.response.start":

                response_started = True

                # Calculate processing time in milliseconds

                process_time = (
                    time.perf_counter() - start
                ) * 1000

                # Add response headers

                response_headers = MutableHeaders(
                    scope=message
                )

                response_headers["X-Request-ID"] = (
                    request_id
                )

                response_headers["X-Process-Time-ms"] = (
                    f"{process_time:.2f}"
                )

                # Record the request in application logs

                status_code = message["status"]

                if status_code >= 500:

                    level = logging.ERROR

                elif status_code >= 400:

                    level = logging.WARNING

                else:

                    level = logging.INFO

                logger.log(
                    level,
                    "%s %s %s %.2fms",
                    scope["method"],
                    scope["path"],
                    status_code,
                    process_time,
                )

            await send(message)

        try:

            # Forward the request to FastAPI

            await self.app(
                scope,
                receive,
                send_with_headers,
            )

        except Exception:

            # Log unexpected exceptions

            logger.exception(
                "Unexpected application error"
            )

            # Do not send a second response if one already started

            if response_started:

                raise

            # Return a standardized internal error response

            response = JSONResponse(
                status_code=500,
                content={
                    "error": {
                        "code": "INTERNAL",
                        "message": "Internal server error",
                        "request_id": request_id,
                    }
                },
            )

            await response(
                scope,
                receive,
                send_with_headers,
            )

        finally:

            # Reset the request context after processing

            request_id_var.reset(token)
