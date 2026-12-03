import pytest

from app.integrations.llm.schemas import LLMReply
from app.modules.chat.dependencies import get_llm_client
from tests.fake_llm import FakeLLM

SETTINGS = "/api/v1/admin/settings"
CHAT = "/api/v1/chat"
REGISTER = "/api/v1/auth/register"
NEW_PLAYER = {
    "name": "New Player",
    "email": "new.player@example.com",
    "phone": "01712345678",
    "password": "a-long-password",
}


@pytest.fixture
def llm(app) -> FakeLLM:
    fake = FakeLLM()
    fake.replies = [LLMReply(text="Hello")]
    app.dependency_overrides[get_llm_client] = lambda: fake
    return fake


def by_key(response) -> dict:
    return {item["key"]: item for item in response.json()}


async def test_admin_sees_defaults_and_can_change_and_reset_a_setting(api, admin_headers):
    first = by_key(await api.get(SETTINGS, headers=admin_headers))
    changed = await api.patch(
        SETTINGS, headers=admin_headers, json={"values": {"assistant_max_tool_rounds": 2}}
    )
    reset = await api.patch(
        SETTINGS, headers=admin_headers, json={"values": {"assistant_max_tool_rounds": None}}
    )

    assert first["assistant_enabled"]["value"] is True
    assert first["assistant_max_tool_rounds"]["is_default"] is True
    assert by_key(changed)["assistant_max_tool_rounds"]["value"] == 2
    assert by_key(changed)["assistant_max_tool_rounds"]["is_default"] is False
    assert by_key(reset)["assistant_max_tool_rounds"]["is_default"] is True


@pytest.mark.parametrize(
    ("values", "status"),
    [
        ({"assistant_max_tool_rounds": 50}, 422),  # above the limit
        ({"assistant_max_tool_rounds": "3"}, 422),  # wrong type
        ({"assistant_enabled": "yes"}, 422),
        ({"knowledge_min_score": 1.5}, 422),
        ({"knowledge_min_score": "0.8"}, 422),
        ({"assistant_instructions": "x" * 1001}, 422),
        ({"jwt_secret_key": "anything"}, 404),  # only listed settings exist
        ({}, 422),
    ],
)
async def test_bad_settings_are_rejected_and_change_nothing(api, admin_headers, values, status):
    response = await api.patch(
        SETTINGS,
        headers=admin_headers,
        json={"values": {**values, "registration_open": False} if values else values},
    )
    after = by_key(await api.get(SETTINGS, headers=admin_headers))

    assert response.status_code == status
    assert after["registration_open"]["value"] is True  # the valid part was not saved either


async def test_only_admins_reach_the_settings(api, player_headers):
    assert (await api.get(SETTINGS, headers=player_headers)).status_code == 403
    assert (
        await api.patch(SETTINGS, headers=player_headers, json={"values": {}})
    ).status_code == 403
    assert (await api.get(SETTINGS)).status_code == 401


async def test_assistant_can_be_switched_off(api, llm, admin_headers, player_headers):
    await api.patch(SETTINGS, headers=admin_headers, json={"values": {"assistant_enabled": False}})

    off = await api.post(CHAT, headers=player_headers, json={"message": "Hi"})
    await api.patch(SETTINGS, headers=admin_headers, json={"values": {"assistant_enabled": True}})
    on = await api.post(CHAT, headers=player_headers, json={"message": "Hi"})

    assert off.status_code == 503
    assert off.json()["error"]["code"] == "ASSISTANT_OFF"
    assert on.status_code == 200


async def test_guests_can_be_kept_out_of_the_assistant(api, llm, admin_headers, player_headers):
    await api.patch(
        SETTINGS, headers=admin_headers, json={"values": {"assistant_guests_allowed": False}}
    )

    guest = await api.post(CHAT, json={"message": "Hi"})
    member = await api.post(CHAT, headers=player_headers, json={"message": "Hi"})

    assert guest.status_code == 403
    assert member.status_code == 200


async def test_extra_instructions_reach_the_assistant(api, llm, admin_headers, player_headers):
    await api.patch(
        SETTINGS,
        headers=admin_headers,
        json={"values": {"assistant_instructions": "Always greet with Assalamu alaikum."}},
    )

    await api.post(CHAT, headers=player_headers, json={"message": "Hi"})

    assert "Assalamu alaikum" in llm.calls[0][0]


async def test_sign_ups_can_be_closed(api, admin_headers):
    await api.patch(SETTINGS, headers=admin_headers, json={"values": {"registration_open": False}})

    closed = await api.post(REGISTER, json=NEW_PLAYER)
    await api.patch(SETTINGS, headers=admin_headers, json={"values": {"registration_open": True}})
    open_again = await api.post(REGISTER, json=NEW_PLAYER)

    assert closed.status_code == 403
    assert open_again.status_code == 201


async def test_status_shows_what_is_set_up_but_never_a_secret(api, admin_headers):
    response = await api.get(f"{SETTINGS}/status", headers=admin_headers)

    assert response.status_code == 200
    assert set(response.json()) >= {"llm_configured", "email_configured", "payments_mode"}
    text = response.text.lower()
    assert "password" not in text
    assert "secret" not in text


async def test_search_threshold_accepts_a_decimal_and_returns_the_number(api, admin_headers):
    saved = await api.patch(
        SETTINGS, headers=admin_headers, json={"values": {"knowledge_min_score": 0.85}}
    )

    assert by_key(saved)["knowledge_min_score"]["value"] == 0.85
