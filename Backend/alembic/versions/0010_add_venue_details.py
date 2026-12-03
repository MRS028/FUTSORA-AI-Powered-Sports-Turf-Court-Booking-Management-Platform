"""add description, phone, facilities and terms to venues

Revision ID: 0010
Revises: 0009
"""

import sqlalchemy as sa
from alembic import op

revision: str = "0010"
down_revision: str | None = "0009"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("venues", sa.Column("description", sa.Text(), nullable=True))
    op.add_column("venues", sa.Column("phone", sa.String(20), nullable=True))
    op.add_column(
        "venues",
        sa.Column("facilities", sa.ARRAY(sa.String(50)), server_default="{}", nullable=False),
    )
    op.add_column("venues", sa.Column("terms", sa.Text(), nullable=True))


def downgrade() -> None:
    for column in ("terms", "facilities", "phone", "description"):
        op.drop_column("venues", column)
