from decimal import Decimal
from typing import Literal
from pydantic import BaseModel, Field, model_validator

class Address(BaseModel):
    line1 : str = Field(min_length=3, max_length=150)
    city : str = Field(min_length=2)
    pincode : str = Field(pattern=r"^[1-9][0-9]{5}$")


class OrderItem(BaseModel):
    sku : str
    qty : int = Field(gt=0,le=20)
    unit_price : Decimal = Field(gt=0, decimal_places=2)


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
