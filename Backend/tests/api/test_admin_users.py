import pytest

from app.modules.users.models import UserRole

USERS = "/api/v1/admin/users"


@pytest.fixture
async def admin(create_user):
    return await create_user("admin@example.com", role=UserRole.ADMIN)


@pytest.mark.parametrize("role", [UserRole.PLAYER, UserRole.STAFF])
async def test_only_admin_can_manage_users(api, create_user, auth_headers, role):
    user = await create_user(role=role)
    headers = auth_headers(user)

    listed = await api.get(USERS, headers=headers)
    updated = await api.patch(f"{USERS}/{user.id}", headers=headers, json={"role": "admin"})

    assert listed.status_code == updated.status_code == 403


async def test_anonymous_request_returns_401(api):
    assert (await api.get(USERS)).status_code == 401


async def test_list_users_with_pagination_filter_and_search(api, admin, create_user, auth_headers):
    await create_user("first@example.com")
    await create_user("second@example.com")
    headers = auth_headers(admin)

    page = (await api.get(USERS, headers=headers, params={"size": 2, "page": 2})).json()
    players = (await api.get(USERS, headers=headers, params={"role": "player"})).json()
    found = (await api.get(USERS, headers=headers, params={"search": "SECOND"})).json()
    wildcard = (await api.get(USERS, headers=headers, params={"search": "%"})).json()

    assert page["total"] == 3 and len(page["items"]) == 1
    assert players["total"] == 2
    assert [user["email"] for user in found["items"]] == ["second@example.com"]
    assert wildcard["total"] == 0
    assert "password_hash" not in page["items"][0]


async def test_role_change_applies_to_an_existing_token(api, admin, create_user, auth_headers):
    player = await create_user()
    player_headers = auth_headers(player)  # token made while still a player

    response = await api.patch(
        f"{USERS}/{player.id}", headers=auth_headers(admin), json={"role": "admin"}
    )

    assert response.status_code == 200
    assert response.json()["role"] == "admin"
    assert (await api.get(USERS, headers=player_headers)).status_code == 200


async def test_deactivated_user_loses_access(api, admin, create_user, auth_headers):
    player = await create_user()

    await api.patch(f"{USERS}/{player.id}", headers=auth_headers(admin), json={"is_active": False})
    response = await api.get("/api/v1/auth/me", headers=auth_headers(player))

    assert response.status_code == 401


async def test_admin_cannot_change_own_account(api, admin, auth_headers):
    response = await api.patch(
        f"{USERS}/{admin.id}", headers=auth_headers(admin), json={"role": "player"}
    )

    assert response.status_code == 422


@pytest.mark.parametrize("body", [{}, {"role": "owner"}, {"password": "new-password"}])
async def test_invalid_update_is_rejected(api, admin, create_user, auth_headers, body):
    player = await create_user()

    response = await api.patch(f"{USERS}/{player.id}", headers=auth_headers(admin), json=body)

    assert response.status_code == 422


async def test_unknown_user_returns_404(api, admin, auth_headers):
    response = await api.get(f"{USERS}/999999", headers=auth_headers(admin))

    assert response.status_code == 404
