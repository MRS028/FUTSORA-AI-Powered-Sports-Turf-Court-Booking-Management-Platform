"""every venue uses 90 minute slots

Revision ID: 0005
Revises: 0004
"""

from datetime import date, datetime, timedelta

import sqlalchemy as sa
from alembic import op

revision: str = "0005"
down_revision: str | None = "0004"
branch_labels = None
depends_on = None

SLOT = 90


def upgrade() -> None:
    connection = op.get_bind()
    for venue_id, open_time, close_time in connection.execute(
        sa.text("SELECT id, open_time, close_time FROM venues")
    ).all():
        opens = datetime.combine(date.today(), open_time)
        closes = datetime.combine(date.today(), close_time)
        if close_time <= open_time:
            closes += timedelta(days=1)
        # opening hours must be a whole number of slots, so the last partial slot is dropped
        minutes = int((closes - opens).total_seconds() // 60)
        new_close = (opens + timedelta(minutes=minutes - minutes % SLOT)).time()
        connection.execute(
            sa.text("UPDATE venues SET slot_minutes = :slot, close_time = :close WHERE id = :id"),
            {"slot": SLOT, "close": new_close, "id": venue_id},
        )


def downgrade() -> None:
    # the old slot length is not stored anywhere, so nothing can be restored
    pass
