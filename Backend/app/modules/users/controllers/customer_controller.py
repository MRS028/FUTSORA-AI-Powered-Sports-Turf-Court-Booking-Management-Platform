from fastapi import APIRouter, Depends, Query

from app.core.dependencies import require_role
from app.core.pagination import Page, Pagination
from app.modules.users.dependencies import UserServiceDep
from app.modules.users.models import UserRole
from app.modules.users.schemas.user import CustomerResponse

# staff need to find a customer before booking for them
router = APIRouter(
    prefix="/customers",
    tags=["customers"],
    dependencies=[Depends(require_role(UserRole.ADMIN, UserRole.STAFF))],
)


@router.get("", response_model=Page[CustomerResponse])
async def list_customers(
    service: UserServiceDep,
    params: Pagination,
    search: str | None = Query(None, max_length=100, description="name, email or phone"),
    ids: list[int] | None = Query(None, max_length=100, description="look up these user ids"),
) -> Page[CustomerResponse]:
    if ids:
        # lookup by id (to show names in booking lists): any role, so old accounts still resolve
        users, total = await service.list_users(params, None, None, None, ids=ids)
    else:
        users, total = await service.list_users(params, UserRole.PLAYER, True, search)
    return Page[CustomerResponse].create(users, total, params)
