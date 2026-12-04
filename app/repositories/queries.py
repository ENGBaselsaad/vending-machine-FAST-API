from sqlalchemy import select


def one(db, model, lock=False, **filters):
    statement = select(model).filter_by(**filters)
    if lock:
        statement = statement.with_for_update().execution_options(populate_existing=True)
    return db.scalars(statement).first()


def rows(db, model, lock=False, order_by=None, **filters):
    statement = select(model).filter_by(**filters).order_by(order_by if order_by is not None else model.id)
    if lock:
        statement = statement.with_for_update().execution_options(populate_existing=True)
    return list(db.scalars(statement))
