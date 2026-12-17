
from datetime import datetime

from tracking_api.errors import (
    InvalidOrderState,
    OrderNotFound,
)
from tracking_api.models import (
    Order,
    OrderCreate,
    OrderStatus,
    ShipmentCreate,
    ShipmentResponse,
    WebhookEvent,
)


# Repository for storing orders and shipments

class OrderRepository:
    """Manage orders and shipment events in memory"""

    def __init__(self) -> None:

        # Store all orders

        self._orders: dict[str, Order] = {}

        self._next_id = 1001

        # Store shipments using AWB numbers

        self._shipments: dict[
            str, ShipmentResponse
        ] = {}

        # Store accepted webhook event IDs

        self._accepted_events: set[str] = set()

        # Store successfully processed event IDs

        self._processed_events: set[str] = set()

        # Store the latest event timestamp for each shipment

        self._last_event_times: dict[
            str, datetime
        ] = {}


    # Create a new order

    def create(
        self,
        request: OrderCreate,
    ) -> Order:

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


    # Retrieve a particular order

    def get(
        self,
        order_id: str,
    ) -> Order:

        order = self._orders.get(order_id)

        if order is None:

            raise OrderNotFound(order_id)

        return order


    # List orders with filtering and pagination

    def list_orders(
        self,
        status: OrderStatus | None = None,
        limit: int = 10,
        offset: int = 0,
    ) -> tuple[list[Order], int]:

        orders = list(self._orders.values())

        if status is not None:

            orders = [
                order
                for order in orders
                if order.status == status
            ]

        total_count = len(orders)

        paginated_orders = orders[
            offset : offset + limit
        ]

        return paginated_orders, total_count


    # Cancel an existing order

    def cancel(
        self,
        order_id: str,
    ) -> Order:

        order = self.get(order_id)

        if order.status == OrderStatus.CANCELLED:

            return order

        if order.status != OrderStatus.CREATED:

            raise InvalidOrderState(
                "Order cannot be cancelled after shipping"
            )

        order.status = OrderStatus.CANCELLED

        return order


    # Register a shipment for an existing order

    def register_shipment(
        self,
        order_id: str,
        request: ShipmentCreate,
    ) -> ShipmentResponse:

        order = self.get(order_id)

        if request.awb in self._shipments:

            existing = self._shipments[request.awb]

            if (
                existing.order_id == order_id
                and existing.courier == request.courier
            ):

                return existing

            raise InvalidOrderState(
                "AWB is already assigned to another shipment"
            )

        if order.status != OrderStatus.CREATED:

            raise InvalidOrderState(
                "Order is not available for shipment registration"
            )

        # This learning version permits one shipment per order

        for shipment in self._shipments.values():

            if shipment.order_id == order_id:

                raise InvalidOrderState(
                    "Order already has a registered shipment"
                )

        shipment = ShipmentResponse(
            order_id=order_id,
            courier=request.courier,
            awb=request.awb,
            status=order.status,
        )

        self._shipments[request.awb] = shipment

        return shipment


    # Check whether a shipment exists

    def has_shipment(
        self,
        awb: str,
    ) -> bool:

        return awb in self._shipments


    # Check and reserve a webhook event ID

    def reserve_event(
        self,
        event_id: str,
    ) -> bool:

        if event_id in self._accepted_events:

            return False

        self._accepted_events.add(event_id)

        return True


    # Release a failed event so it can be retried

    def release_event(
        self,
        event_id: str,
    ) -> None:

        self._accepted_events.discard(event_id)


    # Check whether an event was processed

    def is_event_processed(
        self,
        event_id: str,
    ) -> bool:

        return event_id in self._processed_events


    # Update the order using a webhook event

    def apply_webhook(
        self,
        event: WebhookEvent,
    ) -> bool:

        # Prevent processing an event twice

        if event.event_id in self._processed_events:

            return False

        # Retrieve shipment using its AWB

        shipment = self._shipments.get(event.awb)

        if shipment is None:

            raise InvalidOrderState(
                f"Shipment {event.awb} not found"
            )

        # Retrieve the associated order

        order = self.get(shipment.order_id)

        # Ignore events older than the latest update

        previous_time = self._last_event_times.get(
            event.awb
        )

        if (
            previous_time is not None
            and event.occurred_at <= previous_time
        ):

            self._processed_events.add(
                event.event_id
            )

            return False

        # Do not overwrite terminal order states

        if order.status in (
            OrderStatus.DELIVERED,
            OrderStatus.CANCELLED,
        ):

            self._processed_events.add(
                event.event_id
            )

            return False

        # Update the order and shipment status

        order.status = event.status

        shipment.status = event.status

        # Save the latest event timestamp

        self._last_event_times[event.awb] = (
            event.occurred_at
        )

        # Mark the event as successfully processed

        self._processed_events.add(
            event.event_id
        )

        return True
