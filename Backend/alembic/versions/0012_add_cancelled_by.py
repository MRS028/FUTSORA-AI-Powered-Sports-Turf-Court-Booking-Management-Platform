"""add bookings.cancelled_by (who cancelled: customer, staff or expired hold)

Revision ID: 0012
Revises: 0011
"""

import sqlalchemy as sa
from alembic import op

revision: str = "0012"
down_revision: str | None = "0011"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("bookings", sa.Column("cancelled_by", sa.String(20), nullable=True))
    # old cancelled bookings: we do not know who cancelled, so they stay empty


def downgrade() -> None:
    op.drop_column("bookings", "cancelled_by")
