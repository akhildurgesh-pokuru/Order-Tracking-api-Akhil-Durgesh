
from fastapi import (
    FastAPI,
    HTTPException,
    Query,
    Response,
    APIRouter,
    Depends,
)

from tracking_api import __version__
from tracking_api.deps import get_repository, verify_api_key
from tracking_api.models import (
    Order,
    OrderCreate,
    OrderResponse,
    OrderStatus,
)
from tracking_api.repository import OrderRepository


app = FastAPI(
    title="FastAPI Application",
    description="To learn creating RESTful APIs",
    version=__version__,
)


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

    order = repository.get(order_id)

    if order is None:
        raise HTTPException(
            status_code=404,
            detail=f"Order {order_id} not found",
        )

    return order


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

    try:
        order = repository.cancel(order_id)

    except ValueError as error:
        raise HTTPException(
            status_code=409,
            detail=str(error),
        ) from error

    if order is None:
        raise HTTPException(
            status_code=404,
            detail=f"Order {order_id} not found",
        )

    return Response(status_code=204)


# Register all router endpoints with FastAPI

app.include_router(router)
