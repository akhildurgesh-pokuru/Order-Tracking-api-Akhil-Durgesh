
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

import httpx

from fastapi import (
    APIRouter,
    Depends,
    FastAPI,
    Query,
    Response,
)

from tracking_api import __version__
from tracking_api.config import get_settings
from tracking_api.couriers import CourierGateway
from tracking_api.deps import (
    get_courier_gateway,
    get_repository,
    verify_api_key,
)
from tracking_api.errors import register_exception_handlers
from tracking_api.models import (
    Order,
    OrderCreate,
    OrderResponse,
    OrderStatus,
    TrackingResponse,
)
from tracking_api.repository import OrderRepository


# Application Lifespan

@asynccontextmanager
async def lifespan(
    app: FastAPI,
) -> AsyncIterator[None]:
    """Manage shared resources during application lifetime."""

    settings = get_settings()

    async with httpx.AsyncClient(
        timeout=settings.courier_timeout_seconds,
    ) as client:

        app.state.courier_gateway = CourierGateway(
            client=client,
            base_url=settings.courier_base_url,
            timeout_seconds=settings.courier_timeout_seconds,
            max_concurrency=settings.courier_max_concurrency,
        )

        yield


# Create the FastAPI application

app = FastAPI(
    title="FastAPI Application",
    description="To learn creating RESTful APIs",
    version=__version__,
    debug=False,
    lifespan=lifespan,
)


# Register centralized exception handlers

register_exception_handlers(app)


# Create one repository for the application

app.state.repository = OrderRepository()


# GET - Check application health

@app.get("/health")
async def check_health() -> dict[str, str]:
    """Check whether the application is running."""

    return {
        "status": "ok",
        "version": __version__,
    }


# Create a protected router

router = APIRouter(
    prefix="/v1",
    dependencies=[Depends(verify_api_key)],
)


# POST - Create a new order

@router.post(
    "/orders",
    response_model=OrderResponse,
    status_code=201,
)
async def create_order(
    order: OrderCreate,
    response: Response,
    repository: OrderRepository = Depends(get_repository),
) -> Order:
    """Create and store a new order."""

    new_order = repository.create(order)

    response.headers["Location"] = (
        f"/v1/orders/{new_order.order_id}"
    )

    return new_order


# GET - List orders with filtering and pagination

@router.get(
    "/orders",
    response_model=list[OrderResponse],
    status_code=200,
)
async def list_orders(
    response: Response,
    status: OrderStatus | None = None,
    limit: int = Query(default=10, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    repository: OrderRepository = Depends(get_repository),
) -> list[Order]:
    """Retrieve filtered and paginated orders."""

    orders, total_count = repository.list_orders(
        status=status,
        limit=limit,
        offset=offset,
    )

    response.headers["X-Total-Count"] = str(total_count)

    return orders


# GET - Retrieve a particular order

@router.get(
    "/orders/{order_id}",
    response_model=OrderResponse,
    status_code=200,
)
async def get_order(
    order_id: str,
    repository: OrderRepository = Depends(get_repository),
) -> Order:
    """Retrieve an order using its ID."""

    return repository.get(order_id)


# DELETE - Cancel an order

@router.delete(
    "/orders/{order_id}",
    status_code=204,
    response_class=Response,
)
async def cancel_order(
    order_id: str,
    repository: OrderRepository = Depends(get_repository),
) -> Response:
    """Cancel an existing order."""

    repository.cancel(order_id)

    return Response(status_code=204)


# GET - Track an order from all courier services

@router.get(
    "/orders/{order_id}/tracking",
    response_model=TrackingResponse,
    status_code=200,
)
async def track_order(
    order_id: str,
    response: Response,
    repository: OrderRepository = Depends(get_repository),
    gateway: CourierGateway = Depends(get_courier_gateway),
) -> TrackingResponse:
    """Retrieve tracking information from all courier services."""

    # Check whether the order exists
    repository.get(order_id)

    # Fetch tracking information from all couriers concurrently
    tracking = await gateway.track_all(order_id)

    # Set response header based on partial results
    response.headers["X-Partial-Result"] = (
        "true" if tracking.partial else "false"
    )

    # Return combined courier tracking information
    return tracking


# Register all router endpoints with FastAPI

app.include_router(router)
