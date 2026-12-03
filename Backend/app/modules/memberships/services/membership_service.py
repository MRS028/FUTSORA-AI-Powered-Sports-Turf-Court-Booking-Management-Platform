"""Membership rules."""

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.db_utils import commit_or_conflict
from app.core.exceptions import BusinessRuleError, NotFoundError
from app.core.pagination import PageParams
from app.modules.memberships.models import Membership
from app.modules.memberships.repositories.membership_repository import MembershipRepository
from app.modules.memberships.schemas.membership import MembershipCreate, MembershipUpdate
from app.modules.notifications.services import events
from app.modules.users.services.user_service import UserService
from app.modules.venues.services.venue_service import VenueService

OVERLAP_MESSAGE = "This user already has a membership of this venue for some of these dates"


class MembershipService:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session
        self.memberships = MembershipRepository(session)
        self.users = UserService(session)
        self.venues = VenueService(session)

    async def list_memberships(
        self, params: PageParams, user_id: int | None = None, venue_id: int | None = None
    ) -> tuple[list[Membership], int]:
        return await self.memberships.list_memberships(
            params.offset, params.size, user_id, venue_id
        )

    async def get_membership(self, membership_id: int) -> Membership:
        membership = await self.memberships.get(membership_id)
        if membership is None:
            raise NotFoundError("Membership not found")
        return membership

    async def create_membership(self, data: MembershipCreate) -> Membership:
        await self.users.get_user(data.user_id)  # 404 if the user does not exist
        venue = await self.venues.get_venue(data.venue_id)

        membership = Membership(**data.model_dump())
        self.memberships.add(membership)
        events.membership_granted(
            self.session, data.user_id, venue.name, membership.discount_percent
        )
        # overlap check ta database constraint kore, tai race condition hoy na
        await commit_or_conflict(self.session, OVERLAP_MESSAGE)
        await self.session.refresh(membership)
        return membership

    async def update_membership(self, membership_id: int, data: MembershipUpdate) -> Membership:
        membership = await self.get_membership(membership_id)
        for field, value in data.model_dump(exclude_unset=True).items():
            setattr(membership, field, value)
        if membership.valid_to < membership.valid_from:
            raise BusinessRuleError("valid_to cannot be before valid_from")

        await commit_or_conflict(self.session, OVERLAP_MESSAGE)
        await self.session.refresh(membership)
        return membership

    async def delete_membership(self, membership_id: int) -> None:
        membership = await self.get_membership(membership_id)
        await self.memberships.delete(membership)
        await self.session.commit()
