from __future__ import annotations

from pydantic import BaseModel, Field


class DestinationRequest(BaseModel):
    destination: str = Field(min_length=1, max_length=150)
    origin: str | None = Field(default=None, max_length=150)
    startDate: str | None = None
    endDate: str | None = None
    travellers: int = Field(default=1, ge=1, le=20)
    budget: float | None = Field(default=None, ge=0)
    categories: list[str] = Field(default_factory=list, max_length=10)
