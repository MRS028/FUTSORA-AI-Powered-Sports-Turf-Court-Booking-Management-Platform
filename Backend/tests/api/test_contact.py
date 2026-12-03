CONTACT = "/api/v1/contact"
ADMIN = "/api/v1/admin/messages"

MESSAGE = {
    "name": "Karim",
    "email": "Karim@Example.com",
    "subject": "Venue question",
    "message": "Do you have a venue with parking in Uttara?",
}


async def test_anyone_can_send_a_message_and_admins_are_told(api, admin_headers):
    sent = await api.post(CONTACT, json=MESSAGE)

    assert sent.status_code == 201
    inbox = (await api.get(ADMIN, headers=admin_headers)).json()
    assert inbox["total"] == 1
    assert inbox["items"][0]["email"] == "karim@example.com"  # lower case
    assert inbox["items"][0]["status"] == "new"
    assert inbox["items"][0]["user_id"] is None
    bell = (await api.get("/api/v1/notifications", headers=admin_headers)).json()
    assert "New contact message" in [item["title"] for item in bell["items"]]


async def test_a_signed_in_user_is_remembered(api, admin_headers, player_headers):
    await api.post(CONTACT, json=MESSAGE, headers=player_headers)

    inbox = (await api.get(ADMIN, headers=admin_headers)).json()
    assert inbox["items"][0]["user_id"] is not None


async def test_bad_messages_are_refused(api):
    short = await api.post(CONTACT, json={**MESSAGE, "message": "hi"})
    bad_email = await api.post(CONTACT, json={**MESSAGE, "email": "nope"})
    extra = await api.post(CONTACT, json={**MESSAGE, "role": "admin"})

    assert {short.status_code, bad_email.status_code, extra.status_code} == {422}


async def test_the_form_is_rate_limited(api):
    codes = [(await api.post(CONTACT, json=MESSAGE)).status_code for _ in range(6)]

    assert codes[:5] == [201] * 5
    assert codes[5] == 429


async def test_only_admins_read_the_inbox(api, player_headers, admin_headers):
    await api.post(CONTACT, json=MESSAGE)

    assert (await api.get(ADMIN)).status_code == 401
    assert (await api.get(ADMIN, headers=player_headers)).status_code == 403
    assert (await api.get(ADMIN, headers=admin_headers)).status_code == 200


async def test_admin_marks_a_message_handled(api, admin_headers):
    await api.post(CONTACT, json=MESSAGE)
    message_id = (await api.get(ADMIN, headers=admin_headers)).json()["items"][0]["id"]

    done = await api.patch(
        f"{ADMIN}/{message_id}", headers=admin_headers, json={"status": "handled"}
    )
    new_only = await api.get(ADMIN, headers=admin_headers, params={"status": "new"})
    missing = await api.patch(f"{ADMIN}/999999", headers=admin_headers, json={"status": "handled"})

    assert done.json()["status"] == "handled"
    assert new_only.json()["total"] == 0
    assert missing.status_code == 404
