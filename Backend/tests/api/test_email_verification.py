# ruff: noqa: F811  (the shop fixture is imported and then used as an argument)
"""Sign-up email: link to confirm, no login before it, safe resend, booking confirmation mail."""

import asyncio

import jwt

from app.core.config import get_settings
from app.core.security import create_access_token, create_email_token
from app.modules.bookings.services.notifications import send_booking_confirmed
from tests.api.test_payments import shop  # noqa: F401
from tests.conftest import TEST_PASSWORD, token_in_mail

REGISTER = "/api/v1/auth/register"
LOGIN = "/api/v1/auth/login"
VERIFY = "/api/v1/auth/verify-email"
RESEND = "/api/v1/auth/resend-verification"
ME = "/api/v1/auth/me"

PLAYER = {
    "name": "Karim <b>Uddin</b>",
    "email": "karim@example.com",
    "phone": "01712345678",
    "password": TEST_PASSWORD,
}


async def register(api):
    response = await api.post(REGISTER, json=PLAYER)
    assert response.status_code == 201
    return response


async def login(api):
    return await api.post(LOGIN, json={"email": PLAYER["email"], "password": TEST_PASSWORD})


async def test_registration_sends_one_mail_with_a_link(api, outbox):
    response = await register(api)

    assert response.json()["email_verified_at"] is None
    assert len(outbox) == 1
    assert outbox[0]["To"] == PLAYER["email"]
    assert "/verify-email?token=" in outbox[0].get_body(("plain",)).get_content()


async def test_user_text_is_escaped_in_the_html_mail(api, outbox):
    await register(api)

    html = outbox[0].get_body(("html",)).get_content()
    assert "<b>Uddin</b>" not in html
    assert "&lt;b&gt;" in html


async def test_cannot_log_in_before_confirming(api):
    await register(api)

    response = await login(api)

    assert response.status_code == 403
    assert response.json()["error"]["code"] == "EMAIL_NOT_VERIFIED"


async def test_wrong_password_does_not_reveal_verification_state(api):
    await register(api)

    response = await api.post(
        LOGIN, json={"email": PLAYER["email"], "password": "wrong-password-1"}
    )

    assert response.status_code == 401


async def test_link_confirms_the_account_and_login_works(api, outbox):
    await register(api)

    confirmed = await api.post(VERIFY, json={"token": token_in_mail(outbox[0])})
    assert confirmed.status_code == 200
    token = (await login(api)).json()["access_token"]
    me = await api.get(ME, headers={"Authorization": f"Bearer {token}"})

    assert me.json()["email_verified_at"] is not None


async def test_using_the_link_twice_is_fine(api, outbox):
    await register(api)
    link_token = token_in_mail(outbox[0])

    assert (await api.post(VERIFY, json={"token": link_token})).status_code == 200
    assert (await api.post(VERIFY, json={"token": link_token})).status_code == 200


async def test_garbage_and_expired_links_are_refused(api, create_user):
    user = await create_user("someone@example.com", email_verified_at=None)
    settings = get_settings()
    expired = jwt.encode(
        {"sub": str(user.id), "email": user.email, "typ": "email_verify", "exp": 1},
        settings.jwt_secret_key.get_secret_value(),
        algorithm=settings.jwt_algorithm,
    )

    for bad in ("not-a-token-at-all", expired):
        response = await api.post(VERIFY, json={"token": bad})
        assert response.status_code == 400
        assert response.json()["error"]["code"] == "INVALID_VERIFICATION_LINK"


async def test_link_for_an_old_email_does_not_work(api, create_user):
    user = await create_user("new@example.com", email_verified_at=None)

    response = await api.post(
        VERIFY, json={"token": create_email_token(user.id, "old@example.com")}
    )

    assert response.status_code == 400


async def test_login_token_is_not_a_verification_link_and_the_reverse(api, create_user):
    user = await create_user("x@example.com", email_verified_at=None)

    as_link = await api.post(VERIFY, json={"token": create_access_token(user.id)})
    as_login = await api.get(
        ME, headers={"Authorization": f"Bearer {create_email_token(user.id, user.email)}"}
    )

    assert as_link.status_code == 400
    assert as_login.status_code == 401


async def test_resend_sends_only_for_unverified_accounts_and_always_answers_the_same(
    api, outbox, create_user
):
    await create_user("done@example.com")  # already verified
    await create_user("open@example.com", email_verified_at=None)

    answers = []
    for email in ("done@example.com", "open@example.com", "nobody@example.com"):
        response = await api.post(RESEND, json={"email": email})
        assert response.status_code == 202
        answers.append(response.json())

    assert answers[0] == answers[1] == answers[2]
    assert [m["To"] for m in outbox] == ["open@example.com"]


async def test_resend_is_rate_limited(api):
    codes = [
        (await api.post(RESEND, json={"email": "spam@example.com"})).status_code for _ in range(4)
    ]

    assert codes == [202, 202, 202, 429]


async def test_mail_failure_does_not_break_registration(api, monkeypatch):
    def broken(settings, message):
        raise OSError("smtp down")

    monkeypatch.setattr("app.integrations.email.mailer.deliver", broken)

    assert (await register(api)).status_code == 201


async def test_unconfigured_mail_is_skipped_quietly(api, outbox, monkeypatch):
    monkeypatch.setattr(get_settings(), "smtp_host", None)

    assert (await register(api)).status_code == 201
    assert outbox == []


async def test_confirming_a_booking_sends_one_mail_after_the_commit(
    api, outbox, monkeypatch, session_factory, shop
):
    monkeypatch.setattr(
        "app.modules.bookings.services.notifications.get_session_factory", lambda: session_factory
    )
    url = f"/api/v1/bookings/{shop['booking_id']}/status"

    response = await api.patch(url, headers=shop["headers"]["staff"], json={"status": "confirmed"})
    await asyncio.sleep(0.5)  # the mail is sent by a background task after the commit

    assert response.status_code == 200
    assert [m["To"] for m in outbox] == ["player@example.com"]
    assert f"Booking #{shop['booking_id']} confirmed" == outbox[0]["Subject"]
    body = outbox[0].get_body(("plain",)).get_content()
    assert "Demo Arena" in body and "Court A" in body
    assert f"INV-{shop['booking_id']:06d}" in body
    # the invoice also travels as a file
    files = [part.get_filename() for part in outbox[0].iter_attachments()]
    assert files == [f"invoice-INV-{shop['booking_id']:06d}.html"]


async def test_failed_confirmation_sends_no_mail(api, outbox, monkeypatch, session_factory, shop):
    monkeypatch.setattr(
        "app.modules.bookings.services.notifications.get_session_factory", lambda: session_factory
    )
    url = f"/api/v1/bookings/{shop['booking_id']}/status"

    # pending -> completed is not allowed, so nothing is committed and nothing is mailed
    response = await api.patch(url, headers=shop["headers"]["staff"], json={"status": "completed"})
    await asyncio.sleep(0.3)

    assert response.status_code == 409
    assert outbox == []


async def test_unknown_booking_sends_nothing(outbox, monkeypatch, session_factory):
    monkeypatch.setattr(
        "app.modules.bookings.services.notifications.get_session_factory", lambda: session_factory
    )

    assert await send_booking_confirmed(999999) is False
    assert outbox == []
