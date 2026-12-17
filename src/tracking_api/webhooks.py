
#it will be useful for verifying signatures, validating request body using HSMAC-256


import hashlib
import hmac
import logging

from fastapi import (
    APIRouter,
    BackgroundTasks,
    Depends,
    Header,
    HTTPException,
    Request,
)

from fastapi.exceptions import RequestValidationError

from pydantic import ValidationError

from tracking_api.config import Settings, get_settings
from tracking_api.deps import (
    get_repository,
    verify_api_key,
)
from tracking_api.models import (
    WebhookEvent,
    WebhookResponse,
)
from tracking_api.repository import OrderRepository


# Create logger for webhook processing

logger = logging.getLogger(__name__)


# Create a protected webhook router

webhook_router = APIRouter(
    prefix="/v1/webhooks",
    tags=["Webhooks"],
    dependencies=[Depends(verify_api_key)],
)


# Generate HMAC-SHA256 signature

def generate_signature(
    raw_body: bytes,
    secret: str,
) -> str:
    """Generate a signature from the exact request body."""

    signature = hmac.new(
        key=secret.encode("utf-8"),
        msg=raw_body,
        digestmod=hashlib.sha256,
    ).hexdigest()

    return f"sha256={signature}"


# Verify the incoming webhook signature

def verify_signature(
    raw_body: bytes,
    signature: str | None,
    secret: str,
) -> None:
    """Reject missing or invalid webhook signatures."""

    if not signature:

        raise HTTPException(
            status_code=401,
            detail="Webhook signature is missing",
        )

    expected_signature = generate_signature(
        raw_body=raw_body,
        secret=secret,
    )

    is_valid = hmac.compare_digest(
        signature.encode("utf-8"),
        expected_signature.encode("utf-8"),
    )

    if not is_valid:

        raise HTTPException(
            status_code=401,
            detail="Invalid webhook signature",
        )


# Process the webhook in a background task

async def process_webhook(
    event: WebhookEvent,
    repository: OrderRepository,
) -> None:
    """Apply an accepted courier event."""

    try:

        updated = repository.apply_webhook(event)

        if updated:

            logger.info(
                "Webhook processed: event_id=%s",
                event.event_id,
            )

        else:

            logger.info(
                "Webhook ignored: event_id=%s",
                event.event_id,
            )

    except Exception:

        # Allow the courier to retry a failed event

        repository.release_event(
            event.event_id
        )

        logger.exception(
            "Webhook processing failed: event_id=%s",
            event.event_id,
        )


# POST - Receive a signed courier webhook

@webhook_router.post(
    "/courier",
    response_model=WebhookResponse,
    response_model_exclude_none=True,
    status_code=202,
    openapi_extra={
        "requestBody": {
            "required": True,
            "content": {
                "application/json": {
                    "schema": WebhookEvent.model_json_schema()
                }
            },
        }
    },
)
async def receive_webhook(
    request: Request,
    background_tasks: BackgroundTasks,
    x_signature: str | None = Header(
        default=None,
        alias="X-Signature",
    ),
    settings: Settings = Depends(get_settings),
    repository: OrderRepository = Depends(
        get_repository
    ),
) -> WebhookResponse:
    """Receive and authenticate a courier webhook."""

    # Read the exact request body

    raw_body = await request.body()

    # Verify the signature before processing JSON

    verify_signature(
        raw_body=raw_body,
        signature=x_signature,
        secret=(
            settings.webhook_secret
            .get_secret_value()
        ),
    )

    # Validate the signed JSON data

    try:

        event = WebhookEvent.model_validate_json(
            raw_body
        )

    except ValidationError as error:

        validation_errors = []

        for item in error.errors():

            validation_errors.append(
                {
                    **item,
                    "loc": (
                        "body",
                        *item["loc"],
                    ),
                }
            )

        raise RequestValidationError(
            validation_errors
        ) from error

    # Check whether the AWB is registered

    if not repository.has_shipment(event.awb):

        raise HTTPException(
            status_code=404,
            detail=f"Shipment {event.awb} not found",
        )

    # Check and reserve the event ID

    is_new_event = repository.reserve_event(
        event.event_id
    )

    if not is_new_event:

        return WebhookResponse(
            accepted=True,
            duplicate=True,
        )

    # Schedule background processing

    background_tasks.add_task(
        process_webhook,
        event,
        repository,
    )

    # Acknowledge the accepted event

    return WebhookResponse(
        accepted=True,
    )
