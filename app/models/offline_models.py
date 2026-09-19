"""Pydantic models for SPOT Offline AI requests and responses."""

from __future__ import annotations

from typing import Any
from pydantic import BaseModel


class OfflineChatRequest(BaseModel):
    """Incoming chat message for the offline AI pipeline."""

    message: str
    destination: str | None = None  # optional hint the client already knows


class OfflineSuggestion(BaseModel):
    """A single destination suggestion produced by the offline engine."""

    destination: str
    reason: str          # human-readable explanation e.g. "Based on your Munnar trip"
    category: str        # e.g. "hill station", "beach", "heritage"
    from_history: bool   # True if the user has actually visited this place before


class OfflineChatResponse(BaseModel):
    """Response from the offline AI pipeline."""

    success: bool
    source: str = "offline"          # always "offline" so the client knows the data origin
    answer: str
    suggestions: list[OfflineSuggestion] = []


class OfflinePlacesResponse(BaseModel):
    """A list of curated places returned without any live enrichment."""

    success: bool
    source: str = "offline_curated"
    places: list[dict[str, Any]] = []


class OfflineSuggestResponse(BaseModel):
    """Smart trip suggestions generated purely from local data."""

    success: bool
    source: str = "offline_smart_engine"
    suggestions: list[OfflineSuggestion] = []
    note: str = ""
