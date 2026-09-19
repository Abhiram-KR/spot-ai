"""
SPOT Offline AI — FastAPI router.

All endpoints here work without a live internet connection.
No external API calls, no Gemini usage.

Routes:
  POST /spot/offline/chat      — main offline chat interface
  GET  /spot/offline/places    — list curated destinations (no live enrichment)
  GET  /spot/offline/suggest   — smart trip suggestions from local data
  GET  /spot/offline/history   — user travel history summary (same data as /travel-history)
"""

from __future__ import annotations

from fastapi import APIRouter, Depends, Query

from app.core.offline_orchestrator import OfflineOrchestrator
from app.database.place_repository import PlaceRepository
from app.database.travel_history_repository import TravelHistoryRepository
from app.models.offline_models import (
    OfflineChatRequest,
    OfflineChatResponse,
    OfflinePlacesResponse,
    OfflineSuggestResponse,
)
from app.services.auth_dependency import get_current_user
from app.services.conversation_context import ConversationContext

router = APIRouter(tags=["SPOT Offline AI"])

# Lazy singletons — initialized on first request, not at import time.
# This prevents Firebase / Firestore initialization errors from breaking
# the router registration when the module is imported.
_orchestrator: "OfflineOrchestrator | None" = None
_history_repo: "TravelHistoryRepository | None" = None


def _get_orchestrator() -> "OfflineOrchestrator":
    global _orchestrator
    if _orchestrator is None:
        _orchestrator = OfflineOrchestrator()
    return _orchestrator


def _get_history_repo() -> "TravelHistoryRepository":
    global _history_repo
    if _history_repo is None:
        _history_repo = TravelHistoryRepository()
    return _history_repo


# ---------------------------------------------------------------------------
# Chat
# ---------------------------------------------------------------------------


@router.post("/chat", response_model=OfflineChatResponse, summary="SPOT Offline chat")
def offline_chat(
    request: OfflineChatRequest,
    current_user: dict = Depends(get_current_user),
) -> OfflineChatResponse:
    """
    Process a message in SPOT Offline Mode.

    Only uses locally stored / curated data — no external APIs, no Gemini.
    Ideal when the device has limited or no connectivity.
    """
    user_id = current_user["uid"]
    ConversationContext.set_user(user_id)
    try:
        return _get_orchestrator().process(request.message, user_id=user_id)
    finally:
        ConversationContext.clear_user()


# ---------------------------------------------------------------------------
# Curated places list
# ---------------------------------------------------------------------------


@router.get("/places", response_model=OfflinePlacesResponse, summary="List curated destinations (offline)")
def offline_places(
    limit: int = Query(default=50, ge=1, le=200),
    _current_user: dict = Depends(get_current_user),
) -> OfflinePlacesResponse:
    """
    Return all curated places from the Firestore library without live enrichment.

    Useful for populating a local cache on the mobile app for fully offline use.
    """
    try:
        from app.database.firebase import get_firestore_client
        db = get_firestore_client()
        docs = db.collection("places").limit(limit).stream()
        places = [doc.to_dict() for doc in docs if doc.to_dict()]
        return OfflinePlacesResponse(success=True, places=places)
    except Exception:
        return OfflinePlacesResponse(success=False, places=[])


# ---------------------------------------------------------------------------
# Smart suggestions
# ---------------------------------------------------------------------------


@router.get("/suggest", response_model=OfflineSuggestResponse, summary="Smart trip suggestions (offline)")
def offline_suggest(
    limit: int = Query(default=5, ge=1, le=20),
    current_user: dict = Depends(get_current_user),
) -> OfflineSuggestResponse:
    """
    Return personalised trip suggestions based on the user's travel history
    and the curated destination library — no network required.
    """
    return _get_orchestrator().get_suggestions(user_id=current_user["uid"], limit=limit)


# ---------------------------------------------------------------------------
# Travel history (offline view — same Firestore data, no live enrichment)
# ---------------------------------------------------------------------------


@router.get("/history", summary="User travel history (offline view)")
def offline_history(
    limit: int = Query(default=50, ge=1, le=100),
    current_user: dict = Depends(get_current_user),
) -> dict:
    """
    Return the user's saved travel history from Firestore.

    This mirrors the /travel-history route but is intentionally grouped under
    the offline prefix to make it clear the data is locally persisted.
    """
    histories = _get_history_repo().list(user_id=current_user["uid"], limit=limit)
    return {
        "success": True,
        "source": "offline_firestore",
        "count": len(histories),
        "history": histories,
    }
