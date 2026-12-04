from contextlib import contextmanager
from datetime import datetime, timezone
from typing import Annotated
from fastapi import APIRouter, Depends, Response, Request
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from sqlalchemy.orm import Session
from app.api.dependencies import get_db
from app.core.exceptions import fail
from app.models import Product, Coin, Order
from app.repositories.queries import rows, one
from app.schemas.requests import Credentials, Quantity, Item, Deposit, Confirmation, ProductCreate, ProductUpdate
from app.schemas.responses import (
    OrderStatus, UserResponse, TokenResponse, ProductResponse, CoinResponse,
    ItemResponse, OrderResponse, CheckoutResponse, CancelResponse,
    LogoutResponse, RestockResponse
)
from app.services import auth_service as auth, order_service as orders, inventory_service as inventory

router = APIRouter(prefix="/api/v1")
Db = Annotated[Session, Depends(get_db)]
bearer = HTTPBearer(auto_error=False)


def verified_token(
    request: Request,
    credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(bearer)]
):
    if not credentials:
        fail("AUTHENTICATION_REQUIRED", "Bearer token required", 401)
    if request.state.claims is None:
        fail("INVALID_SESSION", "Invalid or expired token", 401)
    return credentials


Token = Annotated[HTTPAuthorizationCredentials, Depends(verified_token)]


def actor(db, token, role=None):
    return auth.authenticate(db, token.credentials if token else None, role)


@contextmanager
def authenticated_transaction(db, token, role=None):
    with db.begin():
        user, session = actor(db, token, role)
        yield user, session


@router.post("/auth/register", status_code=201, tags=["Auth"], response_model=UserResponse)
def register(data: Credentials, db: Db):
    with db.begin():
        return auth.register(db, data)


@router.post("/auth/login", tags=["Auth"], response_model=TokenResponse)
def login(data: Credentials, db: Db):
    with db.begin():
        return auth.login(db, data)


@router.get("/auth/me", tags=["Auth"], response_model=UserResponse)
def me(db: Db, token: Token):
    with authenticated_transaction(db, token) as (user, _):
        return auth.profile(user)


@router.post("/auth/logout", tags=["Auth"], response_model=LogoutResponse)
def logout(db: Db, token: Token):
    with authenticated_transaction(db, token) as (user, session):
        order = orders.active_order(db, user)
        result = orders.cancel(db, order) if order else None
        session.revoked_at = datetime.now(timezone.utc)
        return {"message": "Logged out", "cancelled_order": result}


@router.get("/products", tags=["Products"], response_model=list[ProductResponse])
def products(db: Db, token: Token, in_stock: bool = False):
    with authenticated_transaction(db, token):
        return [inventory.product_view(p) for p in rows(db, Product, is_active=True) if not in_stock or p.quantity > 0]


@router.get("/products/{product_id}", tags=["Products"], response_model=ProductResponse)
def product(product_id: int, db: Db, token: Token):
    with authenticated_transaction(db, token):
        return inventory.product_view(inventory.product(db, product_id))


@router.post("/orders", status_code=201, tags=["Orders"], response_model=OrderResponse)
def create_order(db: Db, token: Token):
    with authenticated_transaction(db, token, "CUSTOMER") as (user, _):
        return orders.create_order(db, user)


@router.get("/orders/active", tags=["Orders"], response_model=OrderResponse)
def active_order(db: Db, token: Token):
    with authenticated_transaction(db, token, "CUSTOMER") as (user, _):
        order = orders.active_order(db, user)
        if not order:
            fail("NO_ACTIVE_ORDER", "No active order", 404)
        return orders.snapshot(db, order)


@router.get("/orders", tags=["Orders"], response_model=list[OrderResponse])
def history(db: Db, token: Token, status: OrderStatus | None = None):
    with authenticated_transaction(db, token, "CUSTOMER") as (user, _):
        return [orders.snapshot(db, o) for o in rows(db, Order, user_id=user.id) if status is None or o.status == status]


@router.get("/orders/{order_id}", tags=["Orders"], response_model=OrderResponse)
def get_order(order_id: int, db: Db, token: Token):
    with authenticated_transaction(db, token, "CUSTOMER") as (user, _):
        return orders.snapshot(db, orders.owned(db, user, order_id))


@contextmanager
def customer_order(db, token, order_id):
    with authenticated_transaction(db, token, "CUSTOMER") as (user, _):
        yield orders.owned(db, user, order_id, True)


@router.post("/orders/{order_id}/items", status_code=201, tags=["Orders"], response_model=ItemResponse)
def add_item(order_id: int, data: Item, db: Db, token: Token):
    with customer_order(db, token, order_id) as order:
        return orders.edit_item(db, order, data.product_id, data.quantity, "add")


@router.put("/orders/{order_id}/items/{product_id}", tags=["Orders"], response_model=ItemResponse)
def update_item(order_id: int, product_id: int, data: Quantity, db: Db, token: Token):
    with customer_order(db, token, order_id) as order:
        return orders.edit_item(db, order, product_id, data.quantity, "set")


@router.delete("/orders/{order_id}/items/{product_id}", status_code=204, tags=["Orders"])
def remove_item(order_id: int, product_id: int, db: Db, token: Token):
    with customer_order(db, token, order_id) as order:
        orders.edit_item(db, order, product_id, 0, "delete")
    return Response(status_code=204)


@router.post("/orders/{order_id}/coins", tags=["Orders"], response_model=OrderResponse)
def deposit(order_id: int, data: Deposit, db: Db, token: Token):
    with customer_order(db, token, order_id) as order:
        return orders.deposit(db, order, data)


@router.post("/orders/{order_id}/confirm-prices", tags=["Orders"], response_model=OrderResponse)
def confirm_prices(order_id: int, data: Confirmation, db: Db, token: Token):
    with customer_order(db, token, order_id) as order:
        return orders.confirm_prices(db, order, data)


@router.post("/orders/{order_id}/checkout", tags=["Orders"], response_model=CheckoutResponse)
def checkout(order_id: int, db: Db, token: Token):
    with customer_order(db, token, order_id) as order:
        return orders.checkout(db, order)


@router.post("/orders/{order_id}/cancel", tags=["Orders"], response_model=CancelResponse)
def cancel(order_id: int, db: Db, token: Token):
    with customer_order(db, token, order_id) as order:
        return orders.cancel(db, order)


@router.get("/admin/products", tags=["Admin"], response_model=list[ProductResponse])
def admin_products(db: Db, token: Token, is_active: bool | None = None):
    with authenticated_transaction(db, token, "ADMIN"):
        return [inventory.product_view(p) for p in rows(db, Product) if is_active is None or p.is_active == is_active]


@router.get("/admin/products/{product_id}", tags=["Admin"], response_model=ProductResponse)
def admin_product(product_id: int, db: Db, token: Token):
    with authenticated_transaction(db, token, "ADMIN"):
        return inventory.product_view(inventory.product(db, product_id, True))


@router.post("/admin/products", status_code=201, tags=["Admin"], response_model=ProductResponse)
def create_product(data: ProductCreate, db: Db, token: Token):
    with authenticated_transaction(db, token, "ADMIN"):
        p = Product(**data.model_dump())
        db.add(p)
        db.flush()
        return inventory.product_view(p)


@router.patch("/admin/products/{product_id}", tags=["Admin"], response_model=ProductResponse)
def update_product(product_id: int, data: ProductUpdate, db: Db, token: Token):
    with authenticated_transaction(db, token, "ADMIN"):
        p = inventory.product(db, product_id, True, True)
        for key, value in data.model_dump(exclude_unset=True).items():
            if value is None:
                fail("VALIDATION_ERROR", "Null values are not allowed", 422)
            setattr(p, key, value)
        return inventory.product_view(p)


@router.post("/admin/products/{product_id}/restock", tags=["Admin"], response_model=RestockResponse)
def restock_product(product_id: int, data: Quantity, db: Db, token: Token):
    with authenticated_transaction(db, token, "ADMIN"):
        return inventory.restock(inventory.product(db, product_id, True, True), data.quantity)


@router.get("/admin/coins", tags=["Admin"], response_model=list[CoinResponse])
def admin_coins(db: Db, token: Token):
    with authenticated_transaction(db, token, "ADMIN"):
        return [{"denomination": c.denomination, "quantity": c.quantity, "total_value": c.denomination * c.quantity} for c in rows(db, Coin, order_by=Coin.denomination)]


@router.post("/admin/coins/{denomination}/restock", tags=["Admin"], response_model=RestockResponse)
def restock_coin(denomination: int, data: Quantity, db: Db, token: Token):
    with authenticated_transaction(db, token, "ADMIN"):
        coin = one(db, Coin, True, denomination=denomination)
        if not coin:
            fail("INVALID_COIN_DENOMINATION", "Unsupported denomination", 422)
        return inventory.restock(coin, data.quantity)
