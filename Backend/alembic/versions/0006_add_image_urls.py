"""add image_url to venues and courts

Revision ID: 0006
Revises: 0005
"""

import sqlalchemy as sa
from alembic import op

revision: str = "0006"
down_revision: str | None = "0005"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("venues", sa.Column("image_url", sa.String(500), nullable=True))
    op.add_column("courts", sa.Column("image_url", sa.String(500), nullable=True))


def downgrade() -> None:
    op.drop_column("courts", "image_url")
    op.drop_column("venues", "image_url")
