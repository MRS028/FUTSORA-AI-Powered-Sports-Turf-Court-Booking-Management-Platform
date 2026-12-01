"""Pagination used by every list endpoint."""

from collections.abc import Sequence
from typing import Annotated, Any

from fastapi import Depends, Query
from pydantic import BaseModel


class PageParams:
    def __init__(
        self,
        page: int = Query(1, ge=1, le=10_000),
        size: int = Query(20, ge=1, le=100),
    ) -> None:
        self.page = page
        self.size = size

    @property
    def offset(self) -> int:
        return (self.page - 1) * self.size


Pagination = Annotated[PageParams, Depends()]


class Page[Item](BaseModel):
    items: list[Item]
    total: int
    page: int
    size: int

    @classmethod
    def create(cls, items: Sequence[Any], total: int, params: PageParams) -> "Page[Item]":
        return cls.model_validate(
            {"items": items, "total": total, "page": params.page, "size": params.size},
            from_attributes=True,
        )
