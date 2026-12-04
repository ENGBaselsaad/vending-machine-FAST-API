
from typing import TYPE_CHECKING

from sqlalchemy import CheckConstraint, ForeignKey, Identity, Integer, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base

if TYPE_CHECKING:
    from app.models.order import Order
    from app.models.coin import Coin


class OrderCoin(Base):
    __tablename__ = "order_coins"

    __table_args__ = (
        UniqueConstraint(
            "order_id",
            "coin_id",
            name="uq_order_coins_order_coin"
        ),
        CheckConstraint(
            "quantity > 0",
            name="ck_order_coins_quantity"
        ),
    )

    id: Mapped[int] = mapped_column(Integer, Identity(), primary_key=True)

    order_id: Mapped[int] = mapped_column(
        ForeignKey("orders.id", ondelete="RESTRICT")
    )

    coin_id: Mapped[int] = mapped_column(
        ForeignKey("coins.id", ondelete="RESTRICT")
    )

    quantity: Mapped[int] = mapped_column(Integer)

    order: Mapped["Order"] = relationship(
        back_populates="coins"
    )

    coin: Mapped["Coin"] = relationship(
        back_populates="order_coins"
    )
