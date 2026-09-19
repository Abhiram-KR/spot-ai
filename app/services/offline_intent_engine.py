"""
Offline Intent Engine — lightweight, zero-network intent detection.

Uses only keyword / regex matching so it works without a Gemini API call.
All intents map to things the OfflineOrchestrator can fulfil from local data.
"""

from __future__ import annotations

import re

# ---------------------------------------------------------------------------
# Supported offline intents
# ---------------------------------------------------------------------------
# offline_place_lookup   → user wants info about a specific destination
# offline_travel_history → user wants to see/summarise their past trips
# offline_suggest_trip   → user wants a suggestion for their next trip
# offline_packing_tips   → user wants a packing / preparation checklist
# offline_general_chat   → catch-all friendly offline fallback
# offline_unsupported    → request explicitly requires live data

# ---------------------------------------------------------------------------
# Keyword maps
# ---------------------------------------------------------------------------

_HISTORY_KEYWORDS = (
    "my trips", "my travel", "travel history", "past trips", "visited",
    "places i've been", "where have i been", "previous trip", "last trip",
    "saved trips", "my journeys", "trip notes",
)

_SUGGEST_KEYWORDS = (
    "suggest", "recommend", "where should i go", "what should i visit",
    "next trip", "somewhere new", "trip idea", "destination idea",
    "where to go", "plan my next", "surprise me", "pick a place",
)

_PLACE_LOOKUP_PATTERNS = (
    r"\babout\s+(.+)",
    r"\btell me (?:about\s+)?(.+)",
    r"\binfo(?:rmation)? (?:on|about)\s+(.+)",
    r"\bshow me\s+(.+)",
    r"\bexplain\s+(.+)",
    r"\bwhat is\s+(.+)",
    r"\bguide to\s+(.+)",
    r"\bdescribe\s+(.+)",
)

_PACKING_KEYWORDS = (
    "pack", "packing", "what to bring", "carry", "checklist",
    "luggage", "bag", "essentials", "what do i need",
)

_LIVE_DATA_KEYWORDS = (
    "weather", "temperature", "forecast", "rain", "sunny",
    "current", "live", "latest", "now", "today",
    "flood", "landslide", "earthquake", "cyclone", "storm",
    "holiday today", "is today a holiday", "bank holiday", "public holiday",
    "price", "cost today", "available", "booking",
)


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------

def detect_offline_intent(query: str) -> dict:
    """
    Detect which offline intent best matches *query*.

    Returns a dict with at minimum:
        {
            "intent": str,          # one of the offline_* values above
            "location": str,        # extracted destination (may be "")
            "raw_query": str,       # the original query
        }
    """
    if not query or not query.strip():
        return _result("offline_general_chat", "", query)

    normalised = query.strip().lower()

    # 1. Check if the request explicitly needs live data — tell the user politely
    if _matches_any(normalised, _LIVE_DATA_KEYWORDS):
        return _result("offline_unsupported", _extract_location(normalised), query)

    # 2. Travel history
    if _matches_any(normalised, _HISTORY_KEYWORDS):
        return _result("offline_travel_history", "", query)

    # 3. Trip suggestion
    if _matches_any(normalised, _SUGGEST_KEYWORDS):
        location_hint = _extract_location(normalised)
        return _result("offline_suggest_trip", location_hint, query)

    # 4. Packing tips
    if _matches_any(normalised, _PACKING_KEYWORDS):
        return _result("offline_packing_tips", _extract_location(normalised), query)

    # 5. Help / feature queries → general chat (must precede place-lookup regex)
    help_phrases = (
        "what can you do", "what can i ask", "how do you work",
        "your features", "help me", "what are you", "who are you",
        "what do you do", "how can you help",
    )
    if _matches_any(normalised, help_phrases):
        return _result("offline_general_chat", "", query)

    # 6. Place lookup — try regex patterns
    for pattern in _PLACE_LOOKUP_PATTERNS:
        match = re.search(pattern, normalised, re.IGNORECASE)
        if match:
            candidate = match.group(1).strip(" ?!.,")
            if len(candidate) > 2:
                return _result("offline_place_lookup", candidate, query)

    # 6. Greeting / tiny queries → general chat
    if _is_greeting(normalised):
        return _result("offline_general_chat", "", query)

    # 7. Any remaining query with a likely place name → place lookup
    location = _extract_location(normalised)
    if location:
        return _result("offline_place_lookup", location, query)

    return _result("offline_general_chat", "", query)


# ---------------------------------------------------------------------------
# Internal helpers
# ---------------------------------------------------------------------------

def _result(intent: str, location: str, raw: str) -> dict:
    return {"intent": intent, "location": location.strip(" ?!.,"), "raw_query": raw}


def _matches_any(text: str, keywords: tuple[str, ...]) -> bool:
    return any(kw in text for kw in keywords)


def _is_greeting(text: str) -> bool:
    cleaned = " ".join(text.split()).strip("!.,? ")
    greetings = {
        "hi", "hello", "hey", "hai", "good morning", "good afternoon",
        "good evening", "hi spot", "hello spot", "hey spot", "hai spot",
        "howdy", "sup", "greetings",
    }
    return cleaned in greetings


def _extract_location(text: str) -> str:
    """
    Best-effort extraction of a destination name using preposition anchors.
    Returns empty string when nothing useful is found.
    """
    patterns = [
        r"\b(?:in|at|for|about|near|to|from)\s+([A-Za-z][A-Za-z .\'-]{1,60}?)(?:\s+(?:trip|tour|visit|travel|hotel|place|places|food|weather)|[?!.,]|$)",
        r"\b([A-Z][a-z]+(?:\s+[A-Z][a-z]+)*)\b",  # Title-cased words as fallback
    ]
    for pattern in patterns:
        match = re.search(pattern, text, re.IGNORECASE)
        if match:
            candidate = match.group(1).strip(" ?!.,")
            # Filter out very common English words that aren't places
            stop_words = {
                "i", "me", "my", "the", "a", "an", "and", "or", "but", "is",
                "are", "was", "were", "be", "been", "have", "has", "had",
                "do", "does", "did", "will", "would", "shall", "should",
                "may", "might", "can", "could", "next", "last", "new",
                "best", "good", "great", "nice", "some", "any", "all",
            }
            if candidate.lower() not in stop_words and len(candidate) > 2:
                return candidate
    return ""
