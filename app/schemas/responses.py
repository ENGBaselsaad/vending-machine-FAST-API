from datetime import datetime
from typing import Literal

from pydantic import BaseModel

OrderStatus = Literal["ACTIVE", "COMPLETED", "CANCELLED"]


class UserResponse(BaseModel):
    id: int
    username: str
    role: Literal["CUSTOMER", "ADMIN"]
    is_active: bool


class TokenResponse(BaseModel):
    access_token: str
    token_type: str
    expires_in: int


class ProductResponse(BaseModel):
    id: int
    name: str
    price: int
    quantity: int
    is_active: bool


class CoinQuantity(BaseModel):
    denomination: int
    quantity: int


class CoinResponse(CoinQuantity):
    total_value: int


class DispensedItem(BaseModel):
    product_id: int
    quantity: int


class ItemResponse(DispensedItem):
    product_name: str
    unit_price: int
    subtotal: int


class OrderResponse(BaseModel):
    id: int
    status: OrderStatus
    items: list[ItemResponse]
    inserted_coins: list[CoinQuantity]
    total_amount: int
    paid_amount: int
    change_amount: int
    refund_amount: int
    remaining_amount: int
    potential_change: int
    prices_changed: bool
    created_at: datetime
    completed_at: datetime | None
    cancelled_at: datetime | None


class CheckoutResponse(BaseModel):
    order_id: int
    status: Literal["COMPLETED"]
    total_amount: int
    paid_amount: int
    change_amount: int
    dispensed_items: list[DispensedItem]
    change_coins: list[CoinQuantity]


class CancelResponse(BaseModel):
    order_id: int
    status: Literal["CANCELLED"]
    refund_amount: int
    refund_coins: list[CoinQuantity]


class LogoutResponse(BaseModel):
    message: str
    cancelled_order: CancelResponse | None


class RestockResponse(BaseModel):
    previous_quantity: int
    added_quantity: int
    current_quantity: int
