from fastapi import APIRouter, status

from app.core.dependencies import ADMIN_ONLY, CurrentUser
from app.core.pagination import Page, Pagination
from app.modules.memberships.dependencies import MembershipServiceDep
from app.modules.memberships.models import Membership
from app.modules.memberships.schemas.membership import (
    MembershipCreate,
    MembershipResponse,
    MembershipUpdate,
)

router = APIRouter(prefix="/memberships", tags=["memberships"])


# /me must be declared before /{membership_id}
@router.get("/me", response_model=Page[MembershipResponse])
async def my_memberships(
    user: CurrentUser, service: MembershipServiceDep, params: Pagination
) -> Page[MembershipResponse]:
    # user id token theke ase, tai onner membership dekha jay na
    items, total = await service.list_memberships(params, user_id=user.id)
    return Page[MembershipResponse].create(items, total, params)


@router.get("", response_model=Page[MembershipResponse], dependencies=ADMIN_ONLY)
async def list_memberships(
    service: MembershipServiceDep,
    params: Pagination,
    user_id: int | None = None,
    venue_id: int | None = None,
) -> Page[MembershipResponse]:
    items, total = await service.list_memberships(params, user_id, venue_id)
    return Page[MembershipResponse].create(items, total, params)


@router.get("/{membership_id}", response_model=MembershipResponse, dependencies=ADMIN_ONLY)
async def get_membership(membership_id: int, service: MembershipServiceDep) -> Membership:
    return await service.get_membership(membership_id)


@router.post(
    "",
    response_model=MembershipResponse,
    status_code=status.HTTP_201_CREATED,
    dependencies=ADMIN_ONLY,
)
async def create_membership(data: MembershipCreate, service: MembershipServiceDep) -> Membership:
    return await service.create_membership(data)


@router.patch("/{membership_id}", response_model=MembershipResponse, dependencies=ADMIN_ONLY)
async def update_membership(
    membership_id: int, data: MembershipUpdate, service: MembershipServiceDep
) -> Membership:
    return await service.update_membership(membership_id, data)


@router.delete("/{membership_id}", status_code=status.HTTP_204_NO_CONTENT, dependencies=ADMIN_ONLY)
async def delete_membership(membership_id: int, service: MembershipServiceDep) -> None:
    await service.delete_membership(membership_id)
