
from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import BigInteger, CheckConstraint, DateTime, ForeignKey, Identity, Integer, String, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base

if TYPE_CHECKING:
    from app.models.user import User
    from app.models.order_item import OrderItem
    from app.models.order_coin import OrderCoin


class Order(Base):
    __tablename__ = "orders"

    __table_args__ = (
        CheckConstraint(
            "status IN ('ACTIVE', 'COMPLETED', 'CANCELLED')",
            name="ck_orders_status"
        ),
        CheckConstraint(
            "total_amount >= 0",
            name="ck_orders_total_amount"
        ),
        CheckConstraint(
            "paid_amount >= 0",
            name="ck_orders_paid_amount"
        ),
        CheckConstraint(
            "change_amount >= 0",
            name="ck_orders_change_amount"
        ),
        CheckConstraint(
            "refund_amount >= 0",
            name="ck_orders_refund_amount"
        ),
        CheckConstraint(
            """
            (
                status = 'ACTIVE'
                AND change_amount = 0
                AND refund_amount = 0
                AND completed_at IS NULL
                AND cancelled_at IS NULL
            )
            OR
            (
                status = 'COMPLETED'
                AND paid_amount >= total_amount
                AND change_amount = paid_amount - total_amount
                AND refund_amount = 0
                AND completed_at IS NOT NULL
                AND cancelled_at IS NULL
            )
            OR
            (
                status = 'CANCELLED'
                AND change_amount = 0
                AND refund_amount = paid_amount
                AND completed_at IS NULL
                AND cancelled_at IS NOT NULL
            )
            """,
            name="ck_orders_state_consistency"
        ),
    )

    id: Mapped[int] = mapped_column(Integer, Identity(), primary_key=True)

    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="RESTRICT")
    )

    status: Mapped[str] = mapped_column(
        String(20),
        server_default="ACTIVE"
    )

    total_amount: Mapped[int] = mapped_column(BigInteger, server_default="0")
    paid_amount: Mapped[int] = mapped_column(BigInteger, server_default="0")
    change_amount: Mapped[int] = mapped_column(BigInteger, server_default="0")
    refund_amount: Mapped[int] = mapped_column(BigInteger, server_default="0")

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now()
    )

    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now()
    )

    completed_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True
    )

    cancelled_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True
    )

    user: Mapped["User"] = relationship(
        back_populates="orders"
    )

    items: Mapped[list["OrderItem"]] = relationship(
        back_populates="order",
        passive_deletes="all"
    )

    coins: Mapped[list["OrderCoin"]] = relationship(
        back_populates="order",
        passive_deletes="all"
    )
