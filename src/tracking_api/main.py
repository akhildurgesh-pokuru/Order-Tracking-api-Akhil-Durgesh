
from fastapi import FastAPI, HTTPException, Query, Response

from tracking_api import __version__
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

repository = OrderRepository()


# GET - Check application health

@app.get("/health")
async def check_health() -> dict[str, str]:
    """Check whether the application is running."""

    return {
        "status": "ok",
        "version": __version__,
    }


# POST - Create a new order

@app.post(
    "/v1/orders",
    response_model=OrderResponse,
    status_code=201,
)
async def create_order(
    order: OrderCreate,
    response: Response,
) -> Order:
    """Create and store a new order."""

    new_order = repository.create(order)

    response.headers["Location"] = (
        f"/v1/orders/{new_order.order_id}"
    )

    return new_order


# GET - List orders with filtering and pagination

@app.get(
    "/v1/orders",
    response_model=list[OrderResponse],
    status_code=200,
)
async def list_orders(
    response: Response,
    status: OrderStatus | None = None,
    limit: int = Query(default=10, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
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

@app.get(
    "/v1/orders/{order_id}",
    response_model=OrderResponse,
    status_code=200,
)
async def get_order(order_id: str) -> Order:
    """Retrieve an order using its ID."""

    order = repository.get(order_id)

    if order is None:
        raise HTTPException(
            status_code=404,
            detail=f"Order {order_id} not found",
        )

    return order


# DELETE - Cancel an order

@app.delete(
    "/v1/orders/{order_id}",
    status_code=204,
    response_class=Response,
)
async def cancel_order(order_id: str) -> Response:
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
