from datetime import datetime, timezone
from app.models import Order, OrderItem, OrderCoin, Product, Coin
from app.repositories.queries import one, rows
from app.core.exceptions import fail
from app.services.change_calculator import exact_change

DENOMINATIONS = (1, 5, 10, 20, 50, 100)
MAX_PAYMENT = 100000
MAX_QUANTITY = 1000000


def owned(db, user, order_id, active=False):
    order = one(db, Order, True, id=order_id, user_id=user.id)
    if not order:
        fail("ORDER_NOT_FOUND", "Order not found", 404)
    if active and order.status != "ACTIVE":
        fail("ORDER_NOT_ACTIVE", "Order is not active")
    return order


def active_order(db, user):
    return one(db, Order, True, user_id=user.id, status="ACTIVE")


def create_order(db, user):
    existing = active_order(db, user)
    if existing:
        fail("ACTIVE_ORDER_EXISTS", "An active order exists", order_id=existing.id)
    order = Order(user_id=user.id)
    db.add(order)
    db.flush()
    return snapshot(db, order)


def item_view(item):
    return {"product_id": item.product_id, "product_name": item.product_name,
            "quantity": item.quantity, "unit_price": item.unit_price,
            "subtotal": item.quantity * item.unit_price}


def deposits(db, order):
    return [{"denomination": row.coin.denomination, "quantity": row.quantity}
            for row in rows(db, OrderCoin, order_id=order.id)]


def snapshot(db, order):
    items = rows(db, OrderItem, order_id=order.id)
    return {"id": order.id, "status": order.status, "items": [item_view(i) for i in items],
            "inserted_coins": deposits(db, order), "total_amount": order.total_amount,
            "paid_amount": order.paid_amount, "change_amount": order.change_amount,
            "refund_amount": order.refund_amount,
            "remaining_amount": max(0, order.total_amount - order.paid_amount),
            "potential_change": max(0, order.paid_amount - order.total_amount),
            "prices_changed": order.status == "ACTIVE" and any(i.product.price != i.unit_price for i in items),
            "created_at": order.created_at, "completed_at": order.completed_at, "cancelled_at": order.cancelled_at}


def recalculate(db, order):
    db.flush()
    order.total_amount = sum(i.quantity * i.unit_price for i in rows(db, OrderItem, order_id=order.id))


def edit_item(db, order, product_id, quantity, mode):
    item = one(db, OrderItem, order_id=order.id, product_id=product_id)
    if mode != "add" and not item:
        fail("ITEM_NOT_FOUND", "Item not found", 404)
    if mode == "delete":
        db.delete(item)
        recalculate(db, order)
        return
    product = one(db, Product, True, id=product_id)
    if not product:
        fail("PRODUCT_NOT_FOUND", "Product not found", 404)
    if not product.is_active:
        fail("PRODUCT_INACTIVE", "Product is inactive")
    quantity += item.quantity if item and mode == "add" else 0
    if quantity > product.quantity or quantity > MAX_QUANTITY:
        fail("INSUFFICIENT_STOCK", "Insufficient stock")
    if item:
        item.quantity = quantity
    else:
        item = OrderItem(order_id=order.id, product_id=product.id, product_name=product.name,
                         unit_price=product.price, quantity=quantity)
        db.add(item)
    recalculate(db, order)
    return item_view(item)


def deposit(db, order, data):
    if data.denomination not in DENOMINATIONS:
        fail("INVALID_COIN_DENOMINATION", "Unsupported denomination", 422)
    amount = data.denomination * data.quantity
    if order.paid_amount + amount > MAX_PAYMENT:
        fail("VALIDATION_ERROR", "Payment limit exceeded", 422)
    coin = one(db, Coin, True, denomination=data.denomination)
    if not coin:
        fail("INTERNAL_ERROR", "Coin inventory is not initialized", 500)
    row = one(db, OrderCoin, order_id=order.id, coin_id=coin.id)
    if row:
        row.quantity += data.quantity
    else:
        db.add(OrderCoin(order_id=order.id, coin_id=coin.id, quantity=data.quantity))
    order.paid_amount += amount
    db.flush()
    return snapshot(db, order)


def locked_products(db, items):
    return {i: one(db, Product, True, id=i) for i in sorted({item.product_id for item in items})}


def confirm_prices(db, order, data):
    items = rows(db, OrderItem, order_id=order.id)
    products = locked_products(db, items)
    accepted = {i.product_id: i for i in data.items}
    if len(accepted) != len(data.items) or set(accepted) != set(products) or any(accepted[i.product_id].quantity != i.quantity for i in items):
        fail("CART_CHANGED", "Cart has changed")
    for item in items:
        product = products[item.product_id]
        if not product.is_active:
            fail("PRODUCT_INACTIVE", "Product is inactive")
        if accepted[item.product_id].accepted_unit_price != product.price:
            fail("PRICE_CHANGED", "Price has changed")
        item.unit_price = product.price
    recalculate(db, order)
    return snapshot(db, order)


def checkout(db, order):
    items = rows(db, OrderItem, order_id=order.id)
    if not items:
        fail("EMPTY_ORDER", "Order is empty")
    products = locked_products(db, items)
    for item in items:
        product = products[item.product_id]
        if not product.is_active:
            fail("PRODUCT_INACTIVE", "Product is inactive")
        if product.quantity < item.quantity:
            fail("INSUFFICIENT_STOCK", "Insufficient stock", product_id=product.id)
        if product.price != item.unit_price:
            fail("PRICE_CHANGED", "Confirm current prices", product_id=product.id, current_price=product.price)
    total = sum(i.quantity * i.unit_price for i in items)
    coins = rows(db, Coin, True, order_by=Coin.denomination)
    inserted = {i.coin_id: i.quantity for i in rows(db, OrderCoin, order_id=order.id)}
    paid = sum(c.denomination * inserted.get(c.id, 0) for c in coins)
    if paid < total:
        fail("INSUFFICIENT_PAYMENT", "Insufficient payment")
    available = {c.denomination: c.quantity + inserted.get(c.id, 0) for c in coins}
    change = exact_change(paid - total, available)
    if change is None:
        fail("EXACT_CHANGE_UNAVAILABLE", "Exact change is unavailable")
    for coin in coins:
        quantity = available[coin.denomination] - change.get(coin.denomination, 0)
        if quantity > 2147483647:
            fail("VALIDATION_ERROR", "Coin inventory capacity exceeded", 422)
        coin.quantity = quantity
    for item in items:
        products[item.product_id].quantity -= item.quantity
    order.total_amount = total
    order.paid_amount = paid
    order.change_amount = paid - total
    order.status = "COMPLETED"
    order.completed_at = datetime.now(timezone.utc)
    return {"order_id": order.id, "status": order.status, "total_amount": total, "paid_amount": paid,
            "change_amount": order.change_amount, "dispensed_items": [{"product_id": i.product_id, "quantity": i.quantity} for i in items],
            "change_coins": [{"denomination": d, "quantity": q} for d, q in sorted(change.items())]}


def cancel(db, order):
    order.status = "CANCELLED"
    order.refund_amount = order.paid_amount
    order.cancelled_at = datetime.now(timezone.utc)
    return {"order_id": order.id, "status": order.status, "refund_amount": order.refund_amount,
            "refund_coins": deposits(db, order)}
