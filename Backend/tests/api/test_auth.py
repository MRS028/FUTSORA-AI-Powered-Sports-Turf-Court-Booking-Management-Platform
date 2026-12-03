from datetime import timedelta

import pytest

from app.core.security import create_access_token
from app.modules.users.models import UserRole
from tests.conftest import token_in_mail

REGISTER = "/api/v1/auth/register"
LOGIN = "/api/v1/auth/login"
ME = "/api/v1/auth/me"
VERIFY = "/api/v1/auth/verify-email"

NEW_PLAYER = {
    "name": "Rahim Uddin",
    "email": "Rahim@Example.com",
    "phone": "01712345678",
    "password": "test-password-123",
}


async def test_register_login_and_me(api, outbox):
    registered = await api.post(REGISTER, json=NEW_PLAYER)
    assert registered.status_code == 201
    assert registered.json()["email"] == "rahim@example.com"
    assert registered.json()["role"] == "player"
    assert "password" not in registered.text
    confirmed = await api.post(VERIFY, json={"token": token_in_mail(outbox[-1])})
    assert confirmed.status_code == 200

    login = await api.post(
        LOGIN, json={"email": "rahim@example.com", "password": NEW_PLAYER["password"]}
    )
    assert login.status_code == 200
    token = login.json()["access_token"]

    me = await api.get(ME, headers={"Authorization": f"Bearer {token}"})
    assert me.status_code == 200
    assert me.json()["name"] == "Rahim Uddin"
    assert "password_hash" not in me.json()


async def test_registration_cannot_choose_a_role(api):
    response = await api.post(REGISTER, json={**NEW_PLAYER, "role": "admin"})

    assert response.status_code == 422


@pytest.mark.parametrize(
    "change",
    [{"email": "not-an-email"}, {"password": "short"}, {"phone": "abc"}, {"name": "   "}],
)
async def test_registration_validates_input(api, change):
    response = await api.post(REGISTER, json={**NEW_PLAYER, **change})

    assert response.status_code == 422


async def test_duplicate_email_returns_409(api):
    await api.post(REGISTER, json=NEW_PLAYER)

    response = await api.post(REGISTER, json={**NEW_PLAYER, "email": "RAHIM@example.com"})

    assert response.status_code == 409


async def test_wrong_email_and_wrong_password_give_the_same_error(api, create_user):
    await create_user("someone@example.com")

    wrong_password = await api.post(
        LOGIN, json={"email": "someone@example.com", "password": "wrong-password"}
    )
    wrong_email = await api.post(
        LOGIN, json={"email": "nobody@example.com", "password": "wrong-password"}
    )

    assert wrong_password.status_code == wrong_email.status_code == 401
    assert wrong_password.json() == wrong_email.json()


async def test_inactive_user_cannot_login_or_use_an_old_token(api, create_user, auth_headers):
    user = await create_user(is_active=False)

    login = await api.post(LOGIN, json={"email": user.email, "password": "test-password-123"})
    me = await api.get(ME, headers=auth_headers(user))

    assert login.status_code == 401
    assert me.status_code == 401


async def test_me_without_token_returns_401(api):
    response = await api.get(ME)

    assert response.status_code == 401
    assert response.headers["WWW-Authenticate"] == "Bearer"


async def test_me_rejects_bad_expired_and_unknown_user_tokens(api, create_user):
    user = await create_user(role=UserRole.ADMIN)
    tokens = [
        "garbage",
        create_access_token(user.id, expires_in=timedelta(seconds=-1)),
        create_access_token(999999),
    ]

    for token in tokens:
        response = await api.get(ME, headers={"Authorization": f"Bearer {token}"})
        assert response.status_code == 401


async def test_sql_injection_text_is_treated_as_plain_data(api, create_user):
    await create_user()

    response = await api.post(LOGIN, json={"email": "' OR 1=1 --", "password": "' OR 1=1 --"})

    assert response.status_code == 401
