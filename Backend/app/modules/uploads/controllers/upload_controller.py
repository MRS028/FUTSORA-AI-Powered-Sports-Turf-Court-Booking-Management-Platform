from typing import Annotated

from fastapi import APIRouter, Depends, File, UploadFile, status
from pydantic import BaseModel

from app.core.dependencies import AdminUser
from app.core.exceptions import BusinessRuleError
from app.integrations.storage.cloudinary import ImageStore, get_image_store

router = APIRouter(prefix="/uploads", tags=["uploads"])

MAX_BYTES = 5 * 1024 * 1024
# the first bytes of a real image; the content type sent by the browser is not trusted
SIGNATURES = (b"\xff\xd8\xff", b"\x89PNG\r\n\x1a\n")


class ImageResponse(BaseModel):
    url: str


def looks_like_image(data: bytes) -> bool:
    is_webp = data[:4] == b"RIFF" and data[8:12] == b"WEBP"
    return is_webp or data.startswith(SIGNATURES)


@router.post("/images", response_model=ImageResponse, status_code=status.HTTP_201_CREATED)
async def upload_image(
    _admin: AdminUser,
    store: Annotated[ImageStore, Depends(get_image_store)],
    file: Annotated[UploadFile, File()],
) -> ImageResponse:
    data = await file.read(MAX_BYTES + 1)  # never read more than the limit allows
    if len(data) > MAX_BYTES:
        raise BusinessRuleError("The image is larger than 5 MB")
    if not looks_like_image(data):
        raise BusinessRuleError("Only JPEG, PNG or WebP images are allowed")
    return ImageResponse(url=await store.upload(data, "upload"))
