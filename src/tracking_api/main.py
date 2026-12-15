from fastapi import FastAPI
from tracking_api import __version__
from tracking_api.models import OrderCreate

app = FastAPI(
    title="fast api application",
    description="To learn creating restful api's",
    version=__version__,
)

@app.get("/health")
async def check_health():
    return {
        "The application is running fine with zero health erros"
    }


@app.post("/v1/orders")
async def create_order(order : OrderCreate) -> dict[str, object]:
    return {
        "message": "Order Validation successfull",
        "total": str(order.total),
        "order": order.model_dump(mode="json"),
    }
