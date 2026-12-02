"""Shared schema pieces: money type and pagination."""
from decimal import Decimal
from typing import Annotated, Generic, TypeVar

from pydantic import BaseModel, Field

# Money: must be greater than 0, at most 2 decimal places
Money = Annotated[Decimal, Field(gt=0, max_digits=16, decimal_places=2)]

T = TypeVar("T")


class Page(BaseModel, Generic[T]):
    items: list[T]
    total: int
    page: int
    page_size: int
