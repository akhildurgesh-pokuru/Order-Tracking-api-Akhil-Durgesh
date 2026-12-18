# this is the main file where it contains all the endpoints
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

import httpx

from fastapi import (
    APIRouter,
    Depends,
    FastAPI,
    HTTPException,
    Query,
    Request,
    Response,
)

from tracking_api import __version__
from tracking_api.config import Settings, get_settings
from tracking_api.couriers import (
    CourierDemoError,
    CourierGateway,
    track_courier_sync,
    track_courier_threaded,
)
from tracking_api.deps import (
    get_courier_gateway,
    get_repository,
    verify_api_key,
)
from tracking_api.errors import register_exception_handlers
from tracking_api.middleware import (
    RequestContextMiddleware,
    configure_logging,
)
from tracking_api.models import (
    CourierTrackingResult,
    Order,
    OrderCreate,
    OrderResponse,
    OrderStatus,
    ShipmentCreate,
    ShipmentResponse,
    TrackingResponse,
)
from tracking_api.repository import OrderRepository
from tracking_api.webhooks import webhook_router


# Configure application logging

configure_logging()


# Application Lifespan

# this is used to manage activities that happen when the application starts and when the application ends
@asynccontextmanager
async def lifespan(
    app: FastAPI,
) -> AsyncIterator[None]:
    """Manage shared resources during application lifetime."""

    settings = get_settings()

    #Creating http client for communicating with external courier service
    async with httpx.AsyncClient(
        timeout=settings.courier_timeout_seconds,
    ) as client:

        app.state.courier_gateway = CourierGateway(
            client=client,
            base_url=settings.courier_base_url,
            timeout_seconds=settings.courier_timeout_seconds,
            max_concurrency=settings.courier_max_concurrency,
        )

        yield  #this states that the application now is ready to accept the requests


# Create the FastAPI application

app = FastAPI(
    title="FastAPI Application",
    description="To learn creating RESTful APIs",
    version=__version__,
    debug=False,
    lifespan=lifespan,
)


# Register request ID and logging middleware

app.add_middleware(
    RequestContextMiddleware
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


# GET - Check application readiness

@app.get("/ready")
async def check_readiness(
    request: Request,
) -> dict[str, str]:
    """Check whether the application is ready."""

    repository = getattr(
        request.app.state,
        "repository",
        None,
    )

    gateway = getattr(
        request.app.state,
        "courier_gateway",
        None,
    )

    if (
        repository is None
        or gateway is None
        or gateway.client.is_closed
    ):

        raise HTTPException(
            status_code=503,
            detail="Application is not ready",
        )

    return {
        "status": "ready"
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

    #this tell the client where the newly created resource can be retrieved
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
    """Retrieve tracking information from all couriers."""

    # Check whether the order exists

    repository.get(order_id)

    # Fetch tracking information concurrently

    tracking = await gateway.track_all(order_id)

    # Set response header

    response.headers["X-Partial-Result"] = (
        "true" if tracking.partial else "false"
    )

    return tracking


# GET - Demonstrate synchronous blocking requests

@router.get(
    "/demo/blocking/{order_id}",
    response_model=CourierTrackingResult,
    status_code=200,
)
async def blocking_tracking(
    order_id: str,
    repository: OrderRepository = Depends(get_repository),
    settings: Settings = Depends(get_settings),
) -> CourierTrackingResult:
    """Demonstrate blocking HTTP inside an async endpoint."""

    repository.get(order_id)

    return track_courier_sync(
        courier="swiftkart",
        order_id=order_id,
        base_url=settings.courier_base_url,
        timeout_seconds=settings.courier_timeout_seconds,
    )


# GET - Demonstrate thread-based courier requests

@router.get(
    "/demo/threaded/{order_id}",
    response_model=CourierTrackingResult,
    status_code=200,
)
async def threaded_tracking(
    order_id: str,
    repository: OrderRepository = Depends(get_repository),
    settings: Settings = Depends(get_settings),
) -> CourierTrackingResult:
    """Demonstrate HTTP requests in a worker thread."""

    repository.get(order_id)

    return await track_courier_threaded(
        courier="swiftkart",
        order_id=order_id,
        base_url=settings.courier_base_url,
        timeout_seconds=settings.courier_timeout_seconds,
    )


# GET - Demonstrate native asynchronous courier requests

@router.get(
    "/demo/async/{order_id}",
    response_model=CourierTrackingResult,
    status_code=200,
)
async def async_tracking(
    order_id: str,
    repository: OrderRepository = Depends(get_repository),
    gateway: CourierGateway = Depends(get_courier_gateway),
) -> CourierTrackingResult:
    """Demonstrate native asynchronous HTTPX requests."""

    repository.get(order_id)

    try:

        return await gateway.track_courier(
            courier="swiftkart",
            order_id=order_id,
        )

    except (TimeoutError, httpx.HTTPError, ValueError) as error:

        raise CourierDemoError(
            "swiftkart tracking failed"
        ) from error


# POST - Register a shipment for an existing order

@router.post(
    "/orders/{order_id}/shipments",
    response_model=ShipmentResponse,
    status_code=201,
)
async def register_shipment(
    order_id: str,
    shipment: ShipmentCreate,
    repository: OrderRepository = Depends(get_repository),
) -> ShipmentResponse:
    """Register a courier shipment for an order."""

    return repository.register_shipment(
        order_id,
        shipment,
    )


# Register all router endpoints with FastAPI

app.include_router(router)


# Register all webhook endpoints with FastAPI

app.include_router(webhook_router)
