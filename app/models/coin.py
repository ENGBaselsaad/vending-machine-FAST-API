
from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import CheckConstraint, DateTime, Identity, Integer, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base

if TYPE_CHECKING:
    from app.models.order_coin import OrderCoin


class Coin(Base):
    __tablename__ = "coins"

    __table_args__ = (
        CheckConstraint(
            "denomination IN (1, 5, 10, 20, 50, 100)",
            name="ck_coins_denomination"
        ),
        CheckConstraint(
            "quantity >= 0",
            name="ck_coins_quantity"
        ),
    )

    id: Mapped[int] = mapped_column(Integer, Identity(), primary_key=True)
    denomination: Mapped[int] = mapped_column(Integer, unique=True)
    quantity: Mapped[int] = mapped_column(Integer, server_default="0")

    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now()
    )

    order_coins: Mapped[list["OrderCoin"]] = relationship(
        back_populates="coin",
        passive_deletes="all"
    )
