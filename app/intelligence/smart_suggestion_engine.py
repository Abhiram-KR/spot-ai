"""
Smart Suggestion Engine — offline, zero-network trip recommender.

Scores curated Firestore destinations against the user's travel history and
returns a ranked list of suggestions with a human-readable reason for each.
No external API calls are made; all data comes from local/Firestore stores.
"""

from __future__ import annotations

from collections import Counter
from typing import Any

from app.models.offline_models import OfflineSuggestion


# ---------------------------------------------------------------------------
# Category normalisation helpers
# ---------------------------------------------------------------------------

_CATEGORY_KEYWORDS: dict[str, list[str]] = {
    "hill station":  ["hill", "mountain", "valley", "altitude", "tea", "mist", "peak", "trekking"],
    "beach":         ["beach", "coast", "sea", "island", "shore", "marine", "bay"],
    "heritage":      ["fort", "palace", "temple", "heritage", "historical", "monument", "museum"],
    "wildlife":      ["wildlife", "national park", "sanctuary", "tiger", "safari", "reserve", "forest"],
    "pilgrimage":    ["temple", "shrine", "pilgrimage", "holy", "sacred", "church", "mosque"],
    "adventure":     ["trek", "trekking", "adventure", "rafting", "climbing", "camping"],
    "backwater":     ["backwater", "lake", "river", "houseboat", "canal"],
    "city":          ["city", "metro", "urban", "shopping", "mall", "market"],
}


def _guess_category(place: dict[str, Any]) -> str:
    """Best-effort category label from a curated place dict."""
    # Use explicit category field if present
    if place.get("category"):
        return str(place["category"]).lower()

    text = " ".join(
        str(place.get(field, "")) for field in ("name", "description", "tags", "type")
    ).lower()

    for category, keywords in _CATEGORY_KEYWORDS.items():
        if any(kw in text for kw in keywords):
            return category

    return "destination"


def _place_name(place: dict[str, Any]) -> str:
    return str(place.get("name") or place.get("id") or "Unknown")


# ---------------------------------------------------------------------------
# Core scoring logic
# ---------------------------------------------------------------------------

class SmartSuggestionEngine:
    """
    Rank curated places against a user's travel history.

    Scoring model (additive):
    +3  → destination category matches user's favourite category
    +2  → destination region / state matches a previously visited region
    +1  → destination is in the curated library (quality signal)
    -5  → user has already visited this exact destination (avoid repetition)
    """

    def suggest(
        self,
        curated_places: list[dict[str, Any]],
        travel_history: list[dict[str, Any]],
        limit: int = 5,
        exclude_visited: bool = False,
    ) -> list[OfflineSuggestion]:
        """
        Return up to *limit* ranked suggestions.

        Args:
            curated_places:  Raw dicts from PlaceRepository / Firestore.
            travel_history:  Raw dicts from TravelHistoryRepository.
            limit:           Maximum number of suggestions to return.
            exclude_visited: When True, never suggest a place the user visited.
        """
        if not curated_places:
            return []

        favourite_categories = self._favourite_categories(travel_history)
        visited_names = self._visited_names(travel_history)
        visited_regions = self._visited_regions(travel_history)

        scored: list[tuple[int, dict[str, Any]]] = []

        for place in curated_places:
            name = _place_name(place)
            category = _guess_category(place)

            if exclude_visited and name.lower() in visited_names:
                continue

            score = 0
            reason_parts: list[str] = []

            # Category affinity
            if favourite_categories and category in favourite_categories:
                score += 3
                reason_parts.append(f"matches your love for {category} trips")

            # Regional affinity
            region = str(place.get("state") or place.get("region") or "").lower()
            if region and region in visited_regions:
                score += 2
                reason_parts.append(f"in a region you've explored before ({region.title()})")

            # Base quality bonus
            score += 1

            # Slight penalty if already visited (keep it in the list but rank lower)
            already_visited = name.lower() in visited_names
            if already_visited:
                score -= 5
                reason_parts.insert(0, "you've been here before")

            reason = self._build_reason(name, reason_parts, travel_history, already_visited)
            scored.append((score, place, reason, already_visited))

        # Sort descending by score
        scored.sort(key=lambda t: t[0], reverse=True)

        suggestions: list[OfflineSuggestion] = []
        for _score, place, reason, already_visited in scored[:limit]:
            suggestions.append(
                OfflineSuggestion(
                    destination=_place_name(place),
                    reason=reason,
                    category=_guess_category(place),
                    from_history=already_visited,
                )
            )

        return suggestions

    # ------------------------------------------------------------------
    # Private helpers
    # ------------------------------------------------------------------

    @staticmethod
    def _favourite_categories(history: list[dict[str, Any]]) -> list[str]:
        """Return categories ordered by frequency in the travel history."""
        cats: list[str] = []
        for item in history:
            raw = (
                item.get("category")
                or item.get("placeCategory")
                or item.get("type")
                or ""
            )
            if raw:
                cats.append(str(raw).lower())
        return [cat for cat, _ in Counter(cats).most_common()]

    @staticmethod
    def _visited_names(history: list[dict[str, Any]]) -> set[str]:
        names: set[str] = set()
        for item in history:
            dest = item.get("destination") or item.get("place") or item.get("name") or ""
            if dest:
                names.add(str(dest).lower())
        return names

    @staticmethod
    def _visited_regions(history: list[dict[str, Any]]) -> set[str]:
        regions: set[str] = set()
        for item in history:
            region = item.get("state") or item.get("region") or ""
            if region:
                regions.add(str(region).lower())
        return regions

    @staticmethod
    def _build_reason(
        place_name: str,
        parts: list[str],
        history: list[dict[str, Any]],
        already_visited: bool,
    ) -> str:
        """Compose a friendly, first-person reason string."""
        if already_visited:
            return f"You visited {place_name} before — a great place to revisit! 🔁"

        if not parts:
            return f"{place_name} is a highly curated destination you haven't explored yet. 🌟"

        if len(parts) == 1:
            return f"{place_name} — {parts[0]}. ✨"

        # Multiple affinity signals
        last_trip = ""
        if history:
            last_dest = history[0].get("destination") or history[0].get("place") or ""
            if last_dest:
                last_trip = f" Based on your trip to {last_dest},"

        return f"{place_name} —{last_trip} {' and '.join(parts)}. 🗺️"
