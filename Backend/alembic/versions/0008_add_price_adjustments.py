"""add price_adjustments (offers and price increases)

Revision ID: 0008
Revises: 0007
"""

import sqlalchemy as sa
from alembic import op

revision: str = "0008"
down_revision: str | None = "0007"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "price_adjustments",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column(
            "venue_id", sa.Integer(), sa.ForeignKey("venues.id", ondelete="CASCADE"), nullable=False
        ),
        sa.Column("court_id", sa.Integer(), sa.ForeignKey("courts.id", ondelete="CASCADE")),
        sa.Column("name", sa.String(100), nullable=False),
        sa.Column("kind", sa.String(20), nullable=False),
        sa.Column("percent", sa.Numeric(5, 2), nullable=False),
        sa.Column("valid_from", sa.Date(), nullable=False),
        sa.Column("valid_to", sa.Date(), nullable=False),
        sa.Column("is_active", sa.Boolean(), server_default=sa.true(), nullable=False),
        sa.CheckConstraint(
            "percent > 0 AND percent <= 300", name="ck_price_adjustments_percent_range"
        ),
        sa.CheckConstraint("valid_to >= valid_from", name="ck_price_adjustments_date_order"),
    )
    op.create_index(
        "ix_price_adjustments_venue_id_dates",
        "price_adjustments",
        ["venue_id", "valid_from", "valid_to"],
    )


def downgrade() -> None:
    op.drop_index("ix_price_adjustments_venue_id_dates", table_name="price_adjustments")
    op.drop_table("price_adjustments")
