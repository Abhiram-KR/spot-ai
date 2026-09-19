"""
Offline Orchestrator — SPOT Offline AI pipeline.

Handles user queries using ONLY locally available data:
  • Curated Firestore destination records (PlaceRepository)
  • User travel history (TravelHistoryRepository)
  • SmartSuggestionEngine (local scoring — no network)
  • OfflineResponseGenerator (no Gemini, no external APIs)

No HTTP calls to external services are made.
No Gemini API calls are made.
This orchestrator is always available regardless of network connectivity.
"""

from __future__ import annotations

from app.database.place_repository import PlaceRepository
from app.database.travel_history_repository import TravelHistoryRepository
from app.intelligence.smart_suggestion_engine import SmartSuggestionEngine
from app.models.offline_models import (
    OfflineChatResponse,
    OfflineSuggestion,
    OfflineSuggestResponse,
)
from app.models.travel_response import TravelResponse
from app.services.offline_intent_engine import detect_offline_intent
from app.services.offline_response_generator import OfflineResponseGenerator
from app.services.conversation_context import ConversationContext


class OfflineOrchestrator:
    """
    SPOT Offline AI orchestrator.

    Dispatches user queries to offline-capable handlers only:
      offline_place_lookup    → curated Firestore destination data
      offline_travel_history  → user's saved travel history
      offline_suggest_trip    → SmartSuggestionEngine ranking
      offline_packing_tips    → static packing checklists
      offline_unsupported     → polite "switch to Online Mode" response
      offline_general_chat    → friendly catch-all offline response
    """

    def __init__(self) -> None:
        self.place_repo = PlaceRepository()
        self.history_repo = TravelHistoryRepository()
        self.suggestion_engine = SmartSuggestionEngine()
        self.response_gen = OfflineResponseGenerator()
        self.context = ConversationContext()

    # ------------------------------------------------------------------
    # Main entry point
    # ------------------------------------------------------------------

    def process(self, user_query: str, user_id: str = "anonymous") -> OfflineChatResponse:
        """
        Process a user query entirely offline.

        Args:
            user_query: The user's message.
            user_id:    Authenticated user ID for history lookups.

        Returns:
            OfflineChatResponse — always succeeds; never raises.
        """
        intent_data = detect_offline_intent(user_query)
        intent = intent_data["intent"]
        location = intent_data.get("location", "")

        if intent == "offline_place_lookup":
            return self._handle_place_lookup(location or user_query, user_query)

        if intent == "offline_travel_history":
            return self._handle_travel_history(user_id)

        if intent == "offline_suggest_trip":
            return self._handle_suggest_trip(user_id, location)

        if intent == "offline_packing_tips":
            return self._handle_packing_tips(location)

        if intent == "offline_unsupported":
            return OfflineChatResponse(
                success=True,
                answer=self.response_gen.generate_unsupported_response(user_query),
            )

        # offline_general_chat — greeting, help, or anything unmatched
        return self._handle_general_chat(user_query)

    # ------------------------------------------------------------------
    # Smart suggestions endpoint (called directly from the API route)
    # ------------------------------------------------------------------

    def get_suggestions(
        self,
        user_id: str = "anonymous",
        location_hint: str = "",
        limit: int = 5,
    ) -> OfflineSuggestResponse:
        """
        Generate smart trip suggestions from local data.
        Called by GET /spot/offline/suggest.
        """
        curated = self._load_all_curated_places()
        history = self._load_history(user_id)
        suggestions = self.suggestion_engine.suggest(curated, history, limit=limit)

        note = ""
        if not history:
            note = "Save some trips first to get personalised suggestions!"
        elif not curated:
            note = "Curated destination library is empty — check back after an admin sync."

        return OfflineSuggestResponse(
            success=True,
            suggestions=suggestions,
            note=note,
        )

    # ------------------------------------------------------------------
    # Intent handlers
    # ------------------------------------------------------------------

    def _handle_place_lookup(self, place_name: str, raw_query: str) -> OfflineChatResponse:
        """Return curated Firestore data for a destination."""
        place = self.place_repo.find(place_name)

        if place:
            answer = self.response_gen.generate_place_response(place)
            return OfflineChatResponse(success=True, answer=answer)

        # Fallback: try stripping filler words and retrying
        cleaned = _strip_filler(place_name)
        if cleaned and cleaned.lower() != place_name.lower():
            place = self.place_repo.find(cleaned)
            if place:
                return OfflineChatResponse(
                    success=True,
                    answer=self.response_gen.generate_place_response(place),
                )

        return OfflineChatResponse(
            success=True,
            answer=self.response_gen.generate_place_not_found(place_name),
        )

    def _handle_travel_history(self, user_id: str) -> OfflineChatResponse:
        """Return a formatted summary of the user's travel history."""
        if user_id == "anonymous":
            return OfflineChatResponse(
                success=True,
                answer=(
                    "🔐 Sign in to see your personal travel history.\n"
                    "Your trips are saved securely and available offline once you log in."
                ),
            )

        history = self._load_history(user_id)
        answer = self.response_gen.generate_history_summary(history)
        return OfflineChatResponse(success=True, answer=answer)

    def _handle_suggest_trip(self, user_id: str, location_hint: str = "") -> OfflineChatResponse:
        """Generate smart suggestions based on history and curated places."""
        curated = self._load_all_curated_places()
        history = self._load_history(user_id)

        suggestions = self.suggestion_engine.suggest(curated, history, limit=5)

        # If we have a location hint, boost exact or regional matches to the top
        if location_hint:
            hint_lower = location_hint.lower()
            boosted = [s for s in suggestions if hint_lower in s.destination.lower() or hint_lower in s.category.lower()]
            rest = [s for s in suggestions if s not in boosted]
            suggestions = boosted + rest

        answer = self.response_gen.generate_suggestions_response(suggestions)
        return OfflineChatResponse(success=True, answer=answer, suggestions=suggestions)

    def _handle_packing_tips(self, location: str) -> OfflineChatResponse:
        """Return a packing checklist, optionally tailored to a destination category."""
        category = ""
        if location:
            place = self.place_repo.find(location)
            if place:
                category = str(place.get("category") or "").lower()

        answer = self.response_gen.generate_packing_tips(location, category)
        return OfflineChatResponse(success=True, answer=answer)

    def _handle_general_chat(self, query: str) -> OfflineChatResponse:
        """Handle greetings, help requests, and unmatched queries."""
        stripped = query.strip().lower()
        greetings = {"hi", "hello", "hey", "hai", "good morning", "good afternoon", "good evening"}
        if " ".join(stripped.split()).strip("!.,? ") in greetings:
            return OfflineChatResponse(success=True, answer=self.response_gen.generate_greeting())

        help_words = {"help", "what can you do", "what can i ask", "features", "how do you work"}
        if any(word in stripped for word in help_words):
            return OfflineChatResponse(success=True, answer=self.response_gen.generate_help())

        return OfflineChatResponse(
            success=True,
            answer=self.response_gen.generate_general_offline_chat(query),
        )

    # ------------------------------------------------------------------
    # Data loaders
    # ------------------------------------------------------------------

    def _load_history(self, user_id: str) -> list:
        """Load user travel history; return empty list on any error."""
        if user_id == "anonymous":
            return []
        try:
            return self.history_repo.list(user_id=user_id, limit=50)
        except Exception:
            return []

    def _load_all_curated_places(self) -> list:
        """
        Load all curated places from Firestore for suggestion ranking.
        PlaceRepository only has a `find` method; we stream the whole collection.
        """
        try:
            from app.database.firebase import get_firestore_client
            db = get_firestore_client()
            docs = db.collection("places").stream()
            return [doc.to_dict() for doc in docs if doc.to_dict()]
        except Exception:
            return []


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

_FILLER_WORDS = {
    "about", "tell me", "tell me about", "what is", "define", "info on",
    "show me", "describe", "explain", "guide to", "history of",
    "teach me", "teach me about", "info", "information",
}


def _strip_filler(text: str) -> str:
    """Remove common lead-in phrases to isolate the place name."""
    lowered = text.lower()
    for filler in sorted(_FILLER_WORDS, key=len, reverse=True):
        if lowered.startswith(filler):
            return text[len(filler):].strip(" ?!.,")
    return text
