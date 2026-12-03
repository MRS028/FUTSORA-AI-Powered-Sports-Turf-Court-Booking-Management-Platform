"""Uploads images to Cloudinary with a signed request (no extra library needed)."""

import hashlib
import time
from typing import Annotated, Protocol

import httpx
from pydantic import AfterValidator, Field

from app.core.config import Settings, get_settings
from app.core.exceptions import AppError, ExternalServiceError

UPLOAD_URL = "https://api.cloudinary.com/v1_1/{cloud}/image/upload"
TIMEOUT_SECONDS = 30


class StorageNotConfiguredError(AppError):
    status_code = 503
    code = "STORAGE_NOT_CONFIGURED"
    default_message = "Image upload is not set up on this server"


class ImageStore(Protocol):
    async def upload(self, data: bytes, filename: str) -> str: ...


class CloudinaryStore:
    def __init__(self, settings: Settings) -> None:
        if not settings.cloudinary_enabled:
            raise StorageNotConfiguredError()
        assert settings.cloudinary_api_secret is not None
        self.cloud = str(settings.cloudinary_cloud_name)
        self.api_key = str(settings.cloudinary_api_key)
        self.secret = settings.cloudinary_api_secret.get_secret_value()
        self.folder = settings.cloudinary_folder

    def _signature(self, params: dict[str, str]) -> str:
        # Cloudinary signs the sorted parameters followed by the API secret
        text = "&".join(f"{key}={params[key]}" for key in sorted(params))
        return hashlib.sha1(f"{text}{self.secret}".encode()).hexdigest()  # noqa: S324 (Cloudinary asks for SHA-1)

    async def upload(self, data: bytes, filename: str) -> str:
        params = {"folder": self.folder, "timestamp": str(int(time.time()))}
        form = {**params, "api_key": self.api_key, "signature": self._signature(params)}
        try:
            async with httpx.AsyncClient(timeout=TIMEOUT_SECONDS) as client:
                response = await client.post(
                    UPLOAD_URL.format(cloud=self.cloud), data=form, files={"file": (filename, data)}
                )
            response.raise_for_status()
            return str(response.json()["secure_url"])
        except (httpx.HTTPError, KeyError, ValueError):
            # the details (and the signature) stay out of the answer
            raise ExternalServiceError("The image could not be uploaded. Try again.") from None


def get_image_store() -> ImageStore:
    return CloudinaryStore(get_settings())


def check_image_url(value: str) -> str:
    """Only our own Cloudinary account may be used as an image address. "" removes the image."""
    if value == "":
        return value
    cloud = get_settings().cloudinary_cloud_name
    if not cloud or not value.startswith(f"https://res.cloudinary.com/{cloud}/"):
        raise ValueError("must be an image uploaded through FUTSORA")
    return value


ImageUrl = Annotated[str, Field(max_length=500), AfterValidator(check_image_url)]
