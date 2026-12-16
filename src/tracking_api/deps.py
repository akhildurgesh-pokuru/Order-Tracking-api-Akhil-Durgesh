import secrets

from fastapi import Depends, HTTPException, Request
from fastapi.security import APIKeyHeader

from tracking_api.config import Settings, get_settings
from tracking_api.repository import OrderRepository

from tracking_api.couriers import CourierGateway

api_key_header = APIKeyHeader(
    name = "X-API-Key",
    auto_error = False
)

def get_repository(request : Request) -> OrderRepository:
    """Returns the repository belongining to the application"""

    repository : OrderRepository = request.app.state.repository

    return repository

async def verify_api_key(
        api_key: str | None = Depends(api_key_header),
        settings: Settings = Depends(get_settings),
) -> None:

    if api_key is None:
        raise HTTPException(
            status_code = 401,
            detail = "API Key is missing",
            headers = {"WWW-Authenticate": "APIKey"},
        )

    is_valid = any(
        secrets.compare_digest(
            api_key.encode("utf-8"),
            valid_key.encode("utf-8"),
        )
        for valid_key in settings.api_keys
    )

    if not is_valid:
        raise HTTPException(
            stauts_code = 401,
            detail = "Invalid API Key",
            headers = {"WWW-Authenticate": "APIKey"},
        )


def get_courier_gateway(
    request: Request,
) -> CourierGateway:
    """Return the application's courier gateway."""

    gateway: CourierGateway = (
        request.app.state.courier_gateway
    )

    return gateway