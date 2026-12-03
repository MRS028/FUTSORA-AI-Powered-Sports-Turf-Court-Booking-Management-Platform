from datetime import datetime

import pytest

from app.modules.chat.services.system_prompt import build_system_prompt


@pytest.mark.parametrize(
    "message, expected",
    [
        ("পার্কিং আছে কি?", "written in Bangla"),
        ("Is parking available?", "written in Latin letters"),
    ],
)
def test_prompt_tells_the_script_of_the_latest_message(message, expected):
    prompt = build_system_prompt(datetime(2027, 1, 4, 18, 30), "player", message)

    assert expected in prompt
    assert "Monday, 04 January 2027, 18:30" in prompt
    assert "role is player" in prompt


def test_a_bangla_booking_request_gets_a_hint_and_the_word_list():
    prompt = build_system_prompt(datetime(2027, 1, 4, 18, 30), "guest", "আমি একটা কোর্ট বুক করতে চাই")

    assert "wants to book a court" in prompt
    assert "Answer in Bangla" in prompt
    assert "সন্ধ্যা = evening" in prompt


def test_other_messages_get_no_booking_hint():
    prompt = build_system_prompt(datetime(2027, 1, 4, 18, 30), "guest", "পার্কিং আছে?")

    assert "wants to book a court" not in prompt
