"""Database queries for memberships."""

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.db_utils import paginate
from app.modules.memberships.models import Membership


class MembershipRepository:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def get(self, membership_id: int) -> Membership | None:
        return await self.session.get(Membership, membership_id)

    async def list_memberships(
        self,
        offset: int,
        limit: int,
        user_id: int | None = None,
        venue_id: int | None = None,
    ) -> tuple[list[Membership], int]:
        statement = select(Membership).order_by(Membership.id)
        if user_id is not None:
            statement = statement.where(Membership.user_id == user_id)
        if venue_id is not None:
            statement = statement.where(Membership.venue_id == venue_id)
        return await paginate(self.session, statement, offset, limit)

    def add(self, membership: Membership) -> None:
        self.session.add(membership)

    async def delete(self, membership: Membership) -> None:
        await self.session.delete(membership)
