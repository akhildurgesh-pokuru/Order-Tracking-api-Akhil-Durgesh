from tracking_api.models import OrderStatus, Order, OrderResponse, OrderCreate

from tracking_api.errors import OrderNotFound, InvalidOrderState

class OrderRepository:

    def __init__(self) -> None:
        self._orders : dict[str, Order] = {}
        self._next_id = 1001

    def create(self, request : OrderCreate) -> Order:

        order_id = f"ORD-{self._next_id}"

        self._next_id += 1

        order = Order(
            order_id=order_id,
            customer_name=request.customer_name,
            phone=request.phone,
            address=request.address,
            items=request.items,
            payment_mode=request.payment_mode,
            cod_amount=request.cod_amount,
            total=request.total,
            status=OrderStatus.CREATED,
        )

        self._orders[order_id] = order
        return order

    def get(self, order_id: str) -> Order:

        order = self._orders.get(order_id)

        if order is None:
            raise OrderNotFound(order_id)

        return order



    def list_orders(
            self,
            status: OrderStatus | None = None,
            limit: int = 10,
            offset: int = 0,
    ) -> tuple[list[Order], int]:

        orders = list(self._orders.values())

        if status is not None:
            orders = [order for order in orders if order.status == status]

        total_count = len(orders)

        paginated_orders = orders[offset : offset + limit]

        return paginated_orders, total_count


    def cancel(self, order_id : str) -> Order | None:
        order = self.get(order_id)

        if order is None:
            return None

        if order.status == OrderStatus.CANCELLED:
            return order

        if order.status != OrderStatus.CREATED:
            raise InvalidOrderState(
                "Order cannot be cancelled after shipping"
            )

        order.status = OrderStatus.CANCELLED

        return order