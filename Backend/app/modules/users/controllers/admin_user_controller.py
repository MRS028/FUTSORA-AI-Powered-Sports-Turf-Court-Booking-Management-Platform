from fastapi import APIRouter, Depends, Query

from app.core.dependencies import AdminUser, require_role
from app.core.pagination import Page, Pagination
from app.modules.users.dependencies import UserServiceDep
from app.modules.users.models import User, UserRole
from app.modules.users.schemas.user import UserResponse, UserUpdateRequest

# router level dependency: every endpoint here is admin only
router = APIRouter(
    prefix="/admin/users",
    tags=["admin: users"],
    dependencies=[Depends(require_role(UserRole.ADMIN))],
)


@router.get("", response_model=Page[UserResponse])
async def list_users(
    service: UserServiceDep,
    params: Pagination,
    role: UserRole | None = None,
    is_active: bool | None = None,
    search: str | None = Query(None, max_length=100, description="name, email or phone"),
) -> Page[UserResponse]:
    users, total = await service.list_users(params, role, is_active, search)
    return Page[UserResponse].create(users, total, params)


@router.get("/{user_id}", response_model=UserResponse)
async def get_user(user_id: int, service: UserServiceDep) -> User:
    return await service.get_user(user_id)


@router.patch("/{user_id}", response_model=UserResponse)
async def update_user(
    user_id: int, data: UserUpdateRequest, admin: AdminUser, service: UserServiceDep
) -> User:
    return await service.update_user(admin, user_id, data)
