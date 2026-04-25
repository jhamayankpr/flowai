from __future__ import annotations

from typing import Any, Generic, List, Optional, TypeVar

from pydantic import BaseModel, Field

T = TypeVar("T")


class Message(BaseModel):
    detail: str


class Paginated(BaseModel, Generic[T]):
    items: List[T]
    total: int = Field(ge=0)


class HealthResponse(BaseModel):
    status: str
    service: str
