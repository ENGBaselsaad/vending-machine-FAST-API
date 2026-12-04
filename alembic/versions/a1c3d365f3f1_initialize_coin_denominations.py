"""Initialize coin denominations

Revision ID: a1c3d365f3f1
Revises: 469addf47609
Create Date: 2026-11-30 14:29:27.122747

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = 'a1c3d365f3f1'
down_revision: Union[str, Sequence[str], None] = '469addf47609'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    coins = sa.table(
        "coins",
        sa.column("denomination", sa.Integer()),
        sa.column("quantity", sa.Integer())
    )

    op.bulk_insert(
        coins,
        [
            {"denomination": 1, "quantity": 0},
            {"denomination": 5, "quantity": 0},
            {"denomination": 10, "quantity": 0},
            {"denomination": 20, "quantity": 0},
            {"denomination": 50, "quantity": 0},
            {"denomination": 100, "quantity": 0}
        ]
    )


def downgrade() -> None:
    op.execute(
        sa.text(
            "DELETE FROM coins "
            "WHERE denomination IN (1, 5, 10, 20, 50, 100)"
        )
    )