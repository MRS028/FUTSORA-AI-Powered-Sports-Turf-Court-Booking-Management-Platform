"""Shared Pydantic building blocks."""

from decimal import Decimal
from typing import Annotated, Any

from pydantic import BaseModel, ConfigDict, Field, StringConstraints, model_validator

# matches NUMERIC(10, 2) in the database
Money = Annotated[Decimal, Field(gt=0, max_digits=10, decimal_places=2)]
Percent = Annotated[Decimal, Field(ge=0, le=100, max_digits=5, decimal_places=2)]


# trimmed strings, so that "   " is not accepted as a name
ShortText = Annotated[str, StringConstraints(strip_whitespace=True, min_length=2, max_length=100)]
TitleText = Annotated[str, StringConstraints(strip_whitespace=True, min_length=2, max_length=150)]
LongText = Annotated[str, StringConstraints(strip_whitespace=True, min_length=2, max_length=255)]


class RequestModel(BaseModel):
    # unknown fields are an error, so a typing mistake is not silently ignored
    model_config = ConfigDict(extra="forbid")


class UpdateModel(RequestModel):
    """Base for PATCH bodies: send only what you want to change."""

    @model_validator(mode="before")
    @classmethod
    def check_fields(cls, data: Any) -> Any:
        if isinstance(data, dict):
            if not data:
                raise ValueError("send at least one field to update")
            if any(value is None for value in data.values()):
                raise ValueError("null is not allowed; leave the field out instead")
        return data
