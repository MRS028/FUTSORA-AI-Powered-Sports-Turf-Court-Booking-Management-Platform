"""Image upload (Cloudinary is replaced by a fake) and the image address rules."""

import httpx
import pytest

from app.core.config import get_settings
from app.integrations.storage.cloudinary import CloudinaryStore, get_image_store
from tests.api.test_payments import shop  # noqa: F401

UPLOAD = "/api/v1/uploads/images"
PNG = b"\x89PNG\r\n\x1a\n" + b"0" * 50
JPEG = b"\xff\xd8\xff\xe0" + b"0" * 50
WEBP = b"RIFF\x00\x00\x00\x00WEBP" + b"0" * 50
GOOD_URL = "https://res.cloudinary.com/testcloud/image/upload/v1/futsora/a.jpg"


class FakeStore:
    def __init__(self) -> None:
        self.uploads: list[bytes] = []

    async def upload(self, data: bytes, filename: str) -> str:
        self.uploads.append(data)
        return GOOD_URL


@pytest.fixture
def store(app) -> FakeStore:
    fake = FakeStore()
    app.dependency_overrides[get_image_store] = lambda: fake
    return fake


def send(api, headers, data: bytes, name: str = "a.png", kind: str = "image/png"):
    return api.post(UPLOAD, headers=headers, files={"file": (name, data, kind)})


@pytest.mark.parametrize("data", [PNG, JPEG, WEBP])
async def test_admin_uploads_real_images(api, admin_headers, store, data):
    response = await send(api, admin_headers, data)

    assert response.status_code == 201
    assert response.json() == {"url": GOOD_URL}
    assert store.uploads == [data]


async def test_only_admin_may_upload(api, player_headers, store, auth_headers, create_user):
    staff = auth_headers(await create_user("staff@example.com", role="staff"))

    assert (await send(api, None, PNG)).status_code == 401
    assert (await send(api, player_headers, PNG)).status_code == 403
    assert (await send(api, staff, PNG)).status_code == 403
    assert store.uploads == []


async def test_fake_content_type_does_not_help(api, admin_headers, store):
    script = b"<script>alert(1)</script>"

    response = await send(api, admin_headers, script, "evil.png", "image/png")

    assert response.status_code == 422
    assert store.uploads == []


async def test_big_files_are_refused(api, admin_headers, store):
    response = await send(api, admin_headers, PNG + b"0" * (5 * 1024 * 1024))

    assert response.status_code == 422
    assert store.uploads == []


async def test_upload_without_cloudinary_settings_says_so(api, admin_headers, monkeypatch):
    monkeypatch.setattr(get_settings(), "cloudinary_api_secret", None)

    response = await send(api, admin_headers, PNG)

    assert response.status_code == 503
    assert response.json()["error"]["code"] == "STORAGE_NOT_CONFIGURED"


async def test_only_our_cloudinary_addresses_can_be_saved(api, shop):  # noqa: F811
    admin = shop["headers"]["admin"]
    court_id = 1

    ok = await api.patch(f"/api/v1/courts/{court_id}", headers=admin, json={"image_url": GOOD_URL})
    other = await api.patch(
        f"/api/v1/courts/{court_id}",
        headers=admin,
        json={"image_url": "https://evil.example/x.jpg"},
    )
    plain = await api.patch(
        f"/api/v1/courts/{court_id}",
        headers=admin,
        json={"image_url": "http://res.cloudinary.com/testcloud/a"},
    )
    cleared = await api.patch(f"/api/v1/courts/{court_id}", headers=admin, json={"image_url": ""})

    assert ok.status_code == 200 and ok.json()["image_url"] == GOOD_URL
    assert other.status_code == 422
    assert plain.status_code == 422
    assert cleared.json()["image_url"] is None


async def test_cloudinary_request_is_signed_and_the_secret_is_not_sent(monkeypatch):
    seen = {}

    def handler(request: httpx.Request) -> httpx.Response:
        seen["body"] = request.content.decode("latin-1")
        return httpx.Response(200, json={"secure_url": GOOD_URL})

    real_client = httpx.AsyncClient
    monkeypatch.setattr(
        "app.integrations.storage.cloudinary.httpx.AsyncClient",
        lambda **kw: real_client(transport=httpx.MockTransport(handler), **kw),
    )

    url = await CloudinaryStore(get_settings()).upload(PNG, "a.png")

    assert url == GOOD_URL
    assert 'name="signature"' in seen["body"]
    assert 'name="api_key"' in seen["body"]
    assert "test-secret" not in seen["body"]


async def test_cloudinary_failure_is_hidden_from_the_user(monkeypatch):
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(401, text="Invalid Signature secret=test-secret")

    real_client = httpx.AsyncClient
    monkeypatch.setattr(
        "app.integrations.storage.cloudinary.httpx.AsyncClient",
        lambda **kw: real_client(transport=httpx.MockTransport(handler), **kw),
    )

    from app.core.exceptions import ExternalServiceError

    with pytest.raises(ExternalServiceError) as error:
        await CloudinaryStore(get_settings()).upload(PNG, "a.png")

    assert "secret" not in error.value.message
