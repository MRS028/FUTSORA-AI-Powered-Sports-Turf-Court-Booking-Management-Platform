"""bookings remember when the customer accepted the venue terms

Revision ID: 0015
Revises: 0014
"""

import sqlalchemy as sa
from alembic import op

revision: str = "0015"
down_revision: str | None = "0014"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("bookings", sa.Column("terms_accepted_at", sa.DateTime(timezone=True)))
    op.add_column("bookings", sa.Column("terms_hash", sa.String(64)))
    # old bookings: nobody recorded the acceptance, so they stay empty


def downgrade() -> None:
    op.drop_column("bookings", "terms_hash")
    op.drop_column("bookings", "terms_accepted_at")
