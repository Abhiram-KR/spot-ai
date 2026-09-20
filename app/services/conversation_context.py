"""Conversation context that is isolated per authenticated user/request."""

from __future__ import annotations

from contextvars import ContextVar
from dataclasses import dataclass, field
from typing import Any


@dataclass
class _UserState:
    last_location: str | None = None
    last_category: str | None = None
    user_coordinates: tuple[float, float] | None = None
    user_locality: str | None = None
    conversation_history: list[dict[str, Any]] = field(default_factory=list)


_current_user: ContextVar[str] = ContextVar("spot_current_user", default="anonymous")
_states: dict[str, _UserState] = {}


class ConversationContext:
    """Maintain short-term context separately for each authenticated user."""

    @classmethod
    def set_user(cls, user_id: str | None) -> None:
        _current_user.set(user_id or "anonymous")

    @classmethod
    def get_user(cls) -> str:
        return _current_user.get()

    @classmethod
    def clear_user(cls) -> None:
        _current_user.set("anonymous")

    @property
    def _state(self) -> _UserState:
        return _states.setdefault(_current_user.get(), _UserState())

    def update_location(self, location: str) -> None:
        if location and location.strip():
            self._state.last_location = location.strip()

    def update_category(self, category: str) -> None:
        if category and category.strip():
            self._state.last_category = category.strip()

    def set_current_user_location(self, lat: float, lng: float, locality: str | None = None) -> None:
        self._state.user_coordinates = (lat, lng)
        if locality:
            self._state.user_locality = locality.strip()

    def get_current_user_location(self) -> dict[str, Any] | None:
        coords = self._state.user_coordinates
        if not coords:
            return None
        return {
            "latitude": coords[0],
            "longitude": coords[1],
            "locality": self._state.user_locality or ""
        }

    def get_last_location(self) -> str | None:
        return self._state.last_location or self._state.user_locality

    def get_last_category(self) -> str | None:
        return self._state.last_category

    def add_to_history(self, user_query: str, bot_response: str, location: str | None = None, category: str | None = None) -> None:
        state = self._state
        state.conversation_history.append({"user_query": user_query, "bot_response": bot_response, "location": location, "category": category})
        if len(state.conversation_history) > 5:
            state.conversation_history = state.conversation_history[-5:]

    def reset(self) -> None:
        state = self._state
        state.last_location = None
        state.last_category = None
        state.conversation_history = []

    def get_context_summary(self) -> str:
        state = self._state
        summary = ""
        if state.last_location:
            summary += f"Last mentioned location: {state.last_location}\n"
        if state.last_category:
            summary += f"Last mentioned category: {state.last_category}\n"
        if state.conversation_history:
            summary += "\nRecent conversation:\n"
            for index, exchange in enumerate(state.conversation_history[-2:], 1):
                summary += f"{index}. User: {exchange['user_query']}\n"
        return summary
