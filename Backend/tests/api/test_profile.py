"""A user changes their own profile, photo and password."""

import pytest

from app.core.config import get_settings
from tests.api.test_uploads import GOOD_URL, PNG, store  # noqa: F401
from tests.conftest import TEST_PASSWORD

ME = "/api/v1/auth/me"
PASSWORD = "/api/v1/auth/change-password"
AVATAR = "/api/v1/uploads/avatar"
LOGIN = "/api/v1/auth/login"


async def test_user_updates_name_and_phone(api, player_headers):
    response = await api.patch(
        ME, headers=player_headers, json={"name": "  New Name ", "phone": "01811111111"}
    )

    assert response.status_code == 200
    assert response.json()["name"] == "New Name"
    assert (await api.get(ME, headers=player_headers)).json()["phone"] == "01811111111"


@pytest.mark.parametrize(
    "body",
    [
        {"role": "admin"},
        {"email": "other@example.com"},
        {"is_active": False},
        {"name": "x"},
        {"phone": "abc"},
        {"name": None},
        {},
    ],
)
async def test_profile_cannot_change_role_email_or_use_bad_values(api, player_headers, body):
    response = await api.patch(ME, headers=player_headers, json=body)

    assert response.status_code == 422
    assert (await api.get(ME, headers=player_headers)).json()["role"] == "player"


async def test_avatar_upload_then_save_and_remove(api, player_headers, store):  # noqa: F811
    uploaded = await api.post(
        AVATAR, headers=player_headers, files={"file": ("me.png", PNG, "image/png")}
    )
    saved = await api.patch(ME, headers=player_headers, json={"avatar_url": uploaded.json()["url"]})
    removed = await api.patch(ME, headers=player_headers, json={"avatar_url": ""})

    assert uploaded.status_code == 201
    assert saved.json()["avatar_url"] == GOOD_URL
    assert removed.json()["avatar_url"] is None


async def test_avatar_must_be_our_own_cloudinary_image_and_a_real_image(
    api,
    player_headers,
    store,  # noqa: F811
):
    foreign = await api.patch(
        ME, headers=player_headers, json={"avatar_url": "https://evil.example/a.png"}
    )
    fake = await api.post(
        AVATAR, headers=player_headers, files={"file": ("a.png", b"<html>", "image/png")}
    )
    big = await api.post(
        AVATAR,
        headers=player_headers,
        files={"file": ("a.png", PNG + b"0" * 2_200_000, "image/png")},
    )

    assert foreign.status_code == 422
    assert fake.status_code == 422
    assert big.status_code == 422
    assert store.uploads == []


async def test_avatar_upload_without_a_login_is_refused(api, store):  # noqa: F811
    response = await api.post(AVATAR, files={"file": ("a.png", PNG, "image/png")})

    assert response.status_code == 401


async def test_avatar_uploads_are_limited(api, player_headers, store):  # noqa: F811
    codes = [
        (
            await api.post(
                AVATAR, headers=player_headers, files={"file": ("a.png", PNG, "image/png")}
            )
        ).status_code
        for _ in range(11)
    ]

    assert codes[:10] == [201] * 10
    assert codes[10] == 429


async def test_change_password_then_login_with_the_new_one(api, create_user, auth_headers):
    user = await create_user("pw@example.com")
    headers = auth_headers(user)

    changed = await api.post(
        PASSWORD,
        headers=headers,
        json={"current_password": TEST_PASSWORD, "new_password": "brand-new-pass-1"},
    )
    old = await api.post(LOGIN, json={"email": user.email, "password": TEST_PASSWORD})
    new = await api.post(LOGIN, json={"email": user.email, "password": "brand-new-pass-1"})

    assert changed.status_code == 200
    assert old.status_code == 401
    assert new.status_code == 200


async def test_change_password_needs_the_current_password(api, player_headers):
    response = await api.post(
        PASSWORD,
        headers=player_headers,
        json={"current_password": "wrong-password-0", "new_password": "brand-new-pass-1"},
    )

    assert response.status_code == 422
    assert "current password" in response.json()["error"]["message"]


async def test_new_password_must_differ_and_be_long_enough(api, player_headers):
    same = await api.post(
        PASSWORD,
        headers=player_headers,
        json={"current_password": TEST_PASSWORD, "new_password": TEST_PASSWORD},
    )
    short = await api.post(
        PASSWORD,
        headers=player_headers,
        json={"current_password": TEST_PASSWORD, "new_password": "short"},
    )

    assert same.status_code == 422
    assert short.status_code == 422


async def test_password_guessing_is_limited(api, player_headers):
    codes = [
        (
            await api.post(
                PASSWORD,
                headers=player_headers,
                json={"current_password": f"guess-number-{i}", "new_password": "brand-new-pass-1"},
            )
        ).status_code
        for i in range(6)
    ]

    assert codes[:5] == [422] * 5
    assert codes[5] == 429


def test_settings_have_the_cloud_name_for_address_checks():
    assert get_settings().cloudinary_cloud_name == "testcloud"
