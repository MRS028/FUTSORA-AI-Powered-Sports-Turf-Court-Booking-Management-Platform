"""venues are open 24 hours by default

Revision ID: 0009
Revises: 0008

00:00 - 00:00 means open all day. Existing venues become 24 hours when their slot length
divides a day evenly (90 minutes does: 16 slots). An admin can limit the hours again.
"""

from alembic import op

revision: str = "0009"
down_revision: str | None = "0008"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute(
        "UPDATE venues SET open_time = '00:00', close_time = '00:00' WHERE 1440 % slot_minutes = 0"
    )


def downgrade() -> None:
    # the old hours are not kept, so there is nothing to restore
    pass
