from __future__ import annotations

from typing import Any

from pydantic import BaseModel, ConfigDict, Field


class SpotChatRequest(BaseModel):
    message: str = Field(min_length=1, max_length=4000)
    destination: str | None = None


class SpotChatResponse(BaseModel):
    success: bool
    chatId: str
    userId: str
    destination: str | None = None
    userMessage: str
    spotResponse: str


class TravelHistoryCreateRequest(BaseModel):
    model_config = ConfigDict(extra="allow")

    destination: str
    startDate: str | None = None
    endDate: str | None = None
    budget: float | int | None = None
    visitedLocations: list[Any] = Field(default_factory=list)
    notes: str | None = None
    experience: str | None = None
    itinerary: list[Any] = Field(default_factory=list)


class TravelHistoryUpdateRequest(BaseModel):
    model_config = ConfigDict(extra="allow")

    destination: str | None = None
    startDate: str | None = None
    endDate: str | None = None
    budget: float | int | None = None
    visitedLocations: list[Any] | None = None
    notes: str | None = None
    experience: str | None = None
    itinerary: list[Any] | None = None
