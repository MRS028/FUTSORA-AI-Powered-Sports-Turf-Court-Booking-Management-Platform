"""prevent overlapping bookings and memberships

Revision ID: 0002
Revises: 0001
"""

from collections.abc import Sequence

from alembic import op

revision: str = "0002"
down_revision: str | None = "0001"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    # lets a GiST index compare plain integers with "="
    op.execute("CREATE EXTENSION IF NOT EXISTS btree_gist")

    # Same court e duita booking er somoy overlap korte parbe na.
    # '[)' means the end time is not included, so 6-7 and 7-8 are both allowed.
    op.execute(
        """
        ALTER TABLE bookings ADD CONSTRAINT bookings_no_overlap
        EXCLUDE USING gist (
            court_id WITH =,
            tstzrange(start_at, end_at, '[)') WITH &&
        ) WHERE (status <> 'cancelled')
        """
    )

    # one user cannot have two active memberships of the same venue on the same day
    op.execute(
        """
        ALTER TABLE memberships ADD CONSTRAINT memberships_no_overlap
        EXCLUDE USING gist (
            user_id WITH =,
            venue_id WITH =,
            daterange(valid_from, valid_to, '[]') WITH &&
        )
        """
    )


def downgrade() -> None:
    op.execute("ALTER TABLE memberships DROP CONSTRAINT memberships_no_overlap")
    op.execute("ALTER TABLE bookings DROP CONSTRAINT bookings_no_overlap")
