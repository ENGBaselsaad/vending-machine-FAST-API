from app.models import Product, Coin
from app.repositories.queries import one, rows
from app.core.exceptions import fail


def product_view(p):
    return {"id": p.id, "name": p.name, "price": p.price, "quantity": p.quantity, "is_active": p.is_active}


def product(db, product_id, admin=False, lock=False):
    p = one(db, Product, lock, id=product_id)
    if not p or (not admin and not p.is_active):
        fail("PRODUCT_NOT_FOUND", "Product not found", 404)
    return p


def restock(row, quantity):
    previous = row.quantity
    if previous + quantity > 2147483647:
        fail("VALIDATION_ERROR", "Inventory capacity exceeded", 422)
    row.quantity += quantity
    return {"previous_quantity": previous, "added_quantity": quantity, "current_quantity": row.quantity}
