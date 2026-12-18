from decimal import Decimal
from typing import Literal
from enum import Enum
from pydantic import BaseModel, Field, model_validator, AwareDatetime
from datetime import datetime

class Address(BaseModel):
    line1 : str = Field(min_length=3, max_length=150)
    city : str = Field(min_length=2)
    pincode : str = Field(pattern=r"^[1-9][0-9]{5}$")


class OrderItem(BaseModel):
    sku : str
    qty : int = Field(gt=0,le=20)
    unit_price : Decimal = Field(gt=0, decimal_places=2)


#Validate the complete incoming order
class OrderCreate(BaseModel):
    customer_name : str = Field(min_length=2, max_length=20)
    phone : str = Field(pattern=r"^[6-9][0-9]{9}$")
    address : Address
    items : list[OrderItem] = Field(min_length=1)
    payment_mode : Literal["COD","PREPAID"]
    cod_amount : Decimal | None = None


    @property
    def total(self) -> Decimal:           #calculate the total prices of all the items
        return sum(
            (item.qty * item.unit_price for item in self.items),
            Decimal("0.00"),
        )

    @model_validator(mode = "after")        #Validating the payments by COD and PREPAID
    def validate_Payement(self):

        if self.payment_mode == "COD":
            if self.cod_amount is None:
                raise ValueError("COD amount is required for COD Orders")

            if self.cod_amount != self.total:
                raise ValueError("COD amount should be equal to total")

        elif self.cod_amount in self.model_fields_set:
            raise ValueError("COD amount must be absent for PREPAID orders")


        return self  


class OrderStatus(str, Enum):                   #Possible statuses of an order

    CREATED = "CREATED"
    IN_TRANSIT = "IN_TRANSIT"
    OUT_FOR_DELIVERY = "OUT_FOR_DELIVERY"
    DELIVERED = "DELIVERED"
    CANCELLED = "CANCELLED"

 
class Order(BaseModel):                    #Internal model used for sorted orders

    order_id: str
    customer_name: str
    phone: str
    address: Address
    items: list[OrderItem]
    payment_mode: Literal["PREPAID", "COD"]
    cod_amount: Decimal | None = None
    total: Decimal
    status: OrderStatus = OrderStatus.CREATED


class OrderResponse(BaseModel):                #public response model returned by the API

    order_id: str
    status: OrderStatus
    total: Decimal



class CourierTrackingResult(BaseModel):
    """Successful tracking result from a courier."""

    courier: str
    status: OrderStatus
    last_update: datetime


class CourierTrackingError(BaseModel):
    """Failed tracking result from a courier."""

    courier: str
    reason: str


class TrackingResponse(BaseModel):
    """Combined tracking information for an order."""

    order_id: str
    results: list[CourierTrackingResult]
    errors: list[CourierTrackingError]
    partial: bool



# Shipment registration request

class ShipmentCreate(BaseModel):
    """Validate shipment registration data."""

    courier: Literal[
        "swiftkart",
        "bluepost",
        "dashline",
    ]

    awb: str = Field(
        min_length=3,
        max_length=50,
    )


# Shipment registration response

class ShipmentResponse(BaseModel):
    """Represent a registered shipment."""

    order_id: str

    courier: str

    awb: str

    status: OrderStatus


# Webhook event request

class WebhookEvent(BaseModel):
    """Validate incoming courier webhook events."""

    event_id: str = Field(
        min_length=1,
        max_length=100,
    )

    awb: str = Field(
        min_length=3,
        max_length=50,
    )

    status: OrderStatus

    occurred_at: AwareDatetime


# Webhook acknowledgement response

class WebhookResponse(BaseModel):
    """Represent webhook acknowledgement."""

    accepted: bool = True

    duplicate: bool | None = None


