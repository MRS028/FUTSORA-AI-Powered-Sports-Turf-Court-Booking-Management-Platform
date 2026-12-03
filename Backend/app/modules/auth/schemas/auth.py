from pydantic import BaseModel, ConfigDict, EmailStr, Field, field_validator

from app.core.schemas import UpdateModel
from app.integrations.storage.cloudinary import ImageUrl


class RegisterRequest(BaseModel):
    # extra="forbid": sending "role": "admin" is an error, not silently accepted
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=False)

    name: str = Field(min_length=2, max_length=100)
    email: EmailStr
    phone: str = Field(pattern=r"^\+?[0-9]{7,15}$", examples=["01700000000"])
    password: str = Field(min_length=8, max_length=128)

    @field_validator("name")
    @classmethod
    def strip_name(cls, value: str) -> str:
        value = value.strip()
        if len(value) < 2:
            raise ValueError("must have at least 2 characters")
        return value

    @field_validator("email")
    @classmethod
    def lowercase_email(cls, value: str) -> str:
        return value.lower()


class LoginRequest(BaseModel):
    email: str = Field(max_length=255)
    password: str = Field(max_length=128)

    @field_validator("email")
    @classmethod
    def normalize_email(cls, value: str) -> str:
        return value.strip().lower()


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    expires_in: int  # seconds


class VerifyEmailRequest(BaseModel):
    token: str = Field(min_length=10, max_length=2000)


class ResendVerificationRequest(BaseModel):
    email: str = Field(max_length=255)

    @field_validator("email")
    @classmethod
    def normalize_email(cls, value: str) -> str:
        return value.strip().lower()


class MessageResponse(BaseModel):
    message: str


class ProfileUpdate(UpdateModel):
    """What a user may change about themselves. Email and role are not here on purpose."""

    name: str | None = Field(None, min_length=2, max_length=100)
    phone: str | None = Field(None, pattern=r"^\+?[0-9]{7,15}$")
    avatar_url: ImageUrl | None = None  # "" removes the photo

    @field_validator("name")
    @classmethod
    def strip_name(cls, value: str | None) -> str | None:
        if value is not None and len(value.strip()) < 2:
            raise ValueError("must have at least 2 characters")
        return value.strip() if value else value


class ChangePasswordRequest(BaseModel):
    current_password: str = Field(max_length=128)
    new_password: str = Field(min_length=8, max_length=128)
