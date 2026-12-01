from typing import Annotated

from fastapi import Depends

from app.core.dependencies import DbSession
from app.modules.memberships.services.membership_service import MembershipService


def get_membership_service(session: DbSession) -> MembershipService:
    return MembershipService(session)


MembershipServiceDep = Annotated[MembershipService, Depends(get_membership_service)]
