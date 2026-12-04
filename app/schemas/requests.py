from pydantic import BaseModel, ConfigDict, Field
from typing import Annotated

Positive = Annotated[int, Field(strict=True, gt=0, le=1000000)]
Money = Annotated[int, Field(strict=True, gt=0, le=1000000000)]

class Input(BaseModel):
    model_config = ConfigDict(extra="forbid")

class Credentials(Input):
    username: str = Field(min_length=1, max_length=50, pattern=r"^[A-Za-z0-9_.-]+$")
    password: str = Field(min_length=1, max_length=256)

class Quantity(Input):
    quantity: Positive

class Item(Quantity):
    product_id: Positive

class Deposit(Input):
    denomination: Positive
    quantity: Positive = 1

class AcceptedItem(Item):
    accepted_unit_price: Money

class Confirmation(Input):
    items: list[AcceptedItem] = Field(max_length=1000)

class ProductCreate(Input):
    name: str = Field(min_length=1, max_length=100)
    price: Money
    quantity: Annotated[int, Field(strict=True, ge=0, le=1000000)] = 0

class ProductUpdate(Input):
    name: str | None = Field(default=None, min_length=1, max_length=100)
    price: Money | None = None
    is_active: bool | None = None
