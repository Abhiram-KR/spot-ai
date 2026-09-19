"""
Offline Response Generator — formats local-data responses with no network calls.

All methods work exclusively from data passed in as arguments (Firestore dicts,
history lists, suggestion objects).  No Gemini API, no external HTTP calls.
"""

from __future__ import annotations

import random
from typing import Any

from app.models.offline_models import OfflineSuggestion

# ---------------------------------------------------------------------------
# Greeting variants for a warm but non-repetitive offline welcome
# ---------------------------------------------------------------------------
_GREETINGS = [
    "Hey! I'm SPOT in Offline Mode 🗺️ — I can explore your saved destinations and travel history with you.",
    "Hi there! Running offline 🔒 — I'll work with your curated places and past trips.",
    "Hello! I'm SPOT Offline 📦 — no internet needed. Let's plan from your travel library!",
]

_UNSUPPORTED_TEMPLATE = (
    "📡 **This needs Online Mode.** I'm currently offline and don't have access to live {feature}.\n\n"
    "Switch to **Online Mode** in the Yatra app and ask me the same question there!"
)

_LIVE_FEATURE_MAP = {
    "weather": "weather data",
    "temperature": "weather data",
    "forecast": "weather forecasts",
    "flood": "live incident updates",
    "landslide": "live incident updates",
    "earthquake": "live incident updates",
    "cyclone": "live incident updates",
    "current": "real-time information",
    "latest": "real-time information",
    "live": "live updates",
    "holiday": "public holiday calendars",
    "price": "live pricing data",
    "booking": "live availability",
}


class OfflineResponseGenerator:
    """Generate structured, friendly responses from local data only."""

    # ------------------------------------------------------------------
    # Place information
    # ------------------------------------------------------------------

    def generate_place_response(self, place: dict[str, Any]) -> str:
        """Format a curated Firestore destination as a readable card."""
        name = place.get("name") or "this destination"
        description = place.get("description") or ""
        category = place.get("category") or ""
        state = place.get("state") or place.get("region") or ""
        highlights = place.get("highlights") or []
        best_time = place.get("bestTime") or place.get("best_time") or ""
        tags = place.get("tags") or []

        lines = [f"📍 **{name}**"]
        if state:
            lines[0] += f"  ·  {state}"

        if description:
            lines.append(f"\n{description}")

        if category:
            lines.append(f"\n**Category:** {category.title()}")

        if highlights:
            lines.append("\n**Highlights:**")
            for hl in highlights[:4]:
                lines.append(f"  • {hl}")

        if best_time:
            lines.append(f"\n**Best time to visit:** {best_time}")

        if tags:
            tag_str = "  ".join(f"`{t}`" for t in tags[:6])
            lines.append(f"\n{tag_str}")

        lines.append(
            "\n\n> 📶 Switch to **Online Mode** for live weather, nearby hotels, and real-time updates."
        )

        return "\n".join(lines)

    def generate_place_not_found(self, place_name: str) -> str:
        """Friendly message when a place isn't in the curated library."""
        return (
            f"🔍 I couldn't find **{place_name}** in my offline library.\n\n"
            "This destination might not be in my curated list yet, or it may be spelled differently.\n"
            "Try another name, or switch to **Online Mode** for a full search."
        )

    # ------------------------------------------------------------------
    # Travel history
    # ------------------------------------------------------------------

    def generate_history_summary(self, history: list[dict[str, Any]]) -> str:
        """Summarise a user's travel history in a warm, personal way."""
        if not history:
            return (
                "📭 You haven't saved any trips yet!\n\n"
                "Use **Online Mode** to explore destinations — I'll remember your trips here."
            )

        lines = [f"🧳 **Your Travel Memories** ({len(history)} trip{'s' if len(history) != 1 else ''})\n"]

        for i, item in enumerate(history[:10], 1):
            dest = item.get("destination") or item.get("place") or "Unknown destination"
            title = item.get("noteTitle") or item.get("title") or ""
            date = item.get("createdAt") or item.get("date") or ""
            date_str = f"  ·  {date[:10]}" if date else ""

            lines.append(f"{i}. 📌 **{dest}**{date_str}")
            if title and title != dest:
                lines.append(f"   *{title}*")

        if len(history) > 10:
            lines.append(f"\n*…and {len(history) - 10} more trip{'s' if len(history) - 10 != 1 else ''}.*")

        lines.append(
            "\n💡 Ask me to **suggest a trip** based on these, or switch to **Online Mode** for full details."
        )

        return "\n".join(lines)

    def generate_no_history(self) -> str:
        return (
            "📭 No travel history found. Start exploring with **Online Mode** "
            "and your trips will appear here for offline access!"
        )

    # ------------------------------------------------------------------
    # Smart suggestions
    # ------------------------------------------------------------------

    def generate_suggestions_response(
        self,
        suggestions: list[OfflineSuggestion],
        query: str = "",
    ) -> str:
        """Format SmartSuggestionEngine results into a readable response."""
        if not suggestions:
            return (
                "🤔 I don't have enough local data to make a personalised suggestion yet.\n\n"
                "Try **Online Mode** for AI-powered recommendations, or save a few trips first!"
            )

        lines = ["✨ **Trip Suggestions — Based on Your Travel Profile**\n"]

        for i, sug in enumerate(suggestions, 1):
            icon = "🔁" if sug.from_history else "🌟"
            lines.append(f"{i}. {icon} **{sug.destination}**  `{sug.category.title()}`")
            lines.append(f"   _{sug.reason}_\n")

        lines.append(
            "💡 Switch to **Online Mode** to get live weather, hotel options, and a full trip plan!"
        )

        return "\n".join(lines)

    # ------------------------------------------------------------------
    # Packing tips
    # ------------------------------------------------------------------

    def generate_packing_tips(self, location: str = "", category: str = "") -> str:
        """Return a curated offline packing checklist."""
        dest_str = f" for **{location}**" if location else ""
        cat = category.lower() if category else ""

        essentials = [
            "✅ Valid ID / passport",
            "✅ Travel tickets & booking confirmations (downloaded offline)",
            "✅ Phone charger & power bank",
            "✅ Cash in local currency (small denominations)",
            "✅ First-aid kit & prescribed medicines",
            "✅ Reusable water bottle",
        ]

        cat_extras: dict[str, list[str]] = {
            "hill station": [
                "🧥 Warm layers / jacket",
                "👟 Trekking shoes with grip",
                "🧴 Sunscreen (UV is stronger at altitude)",
                "🔦 Torch / headlamp",
            ],
            "beach": [
                "🕶️ Sunglasses & sunscreen SPF 50+",
                "👙 Swimwear & quick-dry towel",
                "🧴 After-sun lotion",
                "🩴 Water-resistant sandals",
            ],
            "heritage": [
                "🧣 Modest clothing (for temple/mosque entry)",
                "📷 Camera / memory cards",
                "👟 Comfortable walking shoes",
                "📖 Small travel guidebook",
            ],
            "wildlife": [
                "🟤 Neutral / khaki clothing (avoid bright colours)",
                "🔭 Binoculars",
                "🦟 Insect repellent",
                "☂️ Light rain poncho",
            ],
        }

        extras = cat_extras.get(cat, [
            "📦 Small backpack for day trips",
            "☂️ Compact umbrella / rain cover",
            "📍 Offline maps downloaded (Google Maps / Maps.me)",
        ])

        lines = [f"🎒 **Packing List{dest_str}**\n", "**Essentials:**"]
        lines.extend(essentials)
        lines.append("\n**Extras:**")
        lines.extend(extras)
        lines.append(
            "\n> 💡 Switch to **Online Mode** to get destination-specific tips based on live weather."
        )

        return "\n".join(lines)

    # ------------------------------------------------------------------
    # Unsupported requests (need live data)
    # ------------------------------------------------------------------

    def generate_unsupported_response(self, query: str) -> str:
        """Politely explain that the request needs Online Mode."""
        query_lower = query.lower()
        feature = "real-time information"
        for keyword, label in _LIVE_FEATURE_MAP.items():
            if keyword in query_lower:
                feature = label
                break
        return _UNSUPPORTED_TEMPLATE.format(feature=feature)

    # ------------------------------------------------------------------
    # General offline chat (greeting, help, fallback)
    # ------------------------------------------------------------------

    def generate_greeting(self) -> str:
        return random.choice(_GREETINGS)  # noqa: S311

    def generate_help(self) -> str:
        return (
            "🔒 **SPOT Offline — What I can do:**\n\n"
            "• 📍 **Explore destinations** — ask about any curated place in my library\n"
            "• 🧳 **View your trips** — see your travel history and saved notes\n"
            "• ✨ **Get suggestions** — personalised trip ideas based on your past travel\n"
            "• 🎒 **Packing tips** — checklists for any destination type\n\n"
            "📶 **Online Mode** adds: live weather · hotel search · AI trip planning · current updates\n"
        )

    def generate_general_offline_chat(self, query: str) -> str:
        """Catch-all friendly response when no specific intent is matched."""
        return (
            f"🔒 I'm in **Offline Mode** and couldn't match your request to local data.\n\n"
            f"Try asking:\n"
            f"  • *'Tell me about Munnar'*\n"
            f"  • *'Show my travel history'*\n"
            f"  • *'Suggest a trip'*\n"
            f"  • *'Packing tips for a beach trip'*\n\n"
            f"Or switch to **Online Mode** for the full SPOT experience! 🌐"
        )
