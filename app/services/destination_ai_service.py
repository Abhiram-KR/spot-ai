from __future__ import annotations

import re

from app.ai.gemini_service import ask_spot


class DestinationAIService:
    """Generate recommendations and rough trip budget guidance from verified inputs."""

    FOOD_CATEGORIES = {"food", "restaurant", "restaurants", "dining", "cuisine"}
    STAY_CATEGORIES = {"stay", "stays", "hotel", "hotels", "accommodation", "lodging"}

    def recommendations(
        self,
        destination: str,
        categories: list[str],
        nearby_places: list[dict],
        hotels: list[dict],
        restaurants: list[dict],
    ) -> list[str]:
        candidates = self._recommendation_candidates(
            categories,
            nearby_places,
            hotels,
            restaurants,
        )
        candidates = list(dict.fromkeys(candidates))[:20]

        prompt = f"""
You are SPOT AI, a travel assistant.

Destination: {destination}
Selected categories: {', '.join(categories) if categories else 'not specified'}

Verified places available from external place data:
{', '.join(candidates) if candidates else 'No live places were returned.'}

Recommend up to 5 places for the traveler.
Rules:
- Use ONLY names from the verified list above.
- Do not invent businesses or attractions.
- Consider the selected categories when present.
- Return one recommendation per line.
- Keep each line concise.
- Do not add numbering or bullets.
"""

        try:
            response = ask_spot(prompt)
            recommendations = []
            allowed = {name.lower(): name for name in candidates}
            for line in response.splitlines():
                cleaned = re.sub(r"^\s*[-*â€¢\d.)]+\s*", "", line).strip()
                if not cleaned:
                    continue
                match = next(
                    (original for lower, original in allowed.items() if lower in cleaned.lower()),
                    None,
                )
                if match and match not in recommendations:
                    recommendations.append(match)
            return recommendations[:5]
        except Exception:
            return candidates[:5]

    @classmethod
    def _recommendation_candidates(
        cls,
        categories: list[str],
        nearby_places: list[dict],
        hotels: list[dict],
        restaurants: list[dict],
    ) -> list[str]:
        """Select only the candidate types requested by the Explore category."""
        normalized = {category.strip().lower() for category in categories if category.strip()}
        wants_food = bool(normalized & cls.FOOD_CATEGORIES)
        wants_stay = bool(normalized & cls.STAY_CATEGORIES)
        wants_attractions = not normalized or bool(
            normalized - cls.FOOD_CATEGORIES - cls.STAY_CATEGORIES
        )

        selected: list[dict] = []
        if wants_attractions:
            selected.extend(nearby_places)
        if wants_food:
            selected.extend(restaurants)
        if wants_stay:
            selected.extend(hotels)
        return [item["name"] for item in selected if item.get("name")]

    def budget_estimate(
        self,
        destination: str,
        start_date: str | None,
        end_date: str | None,
        travellers: int,
        target_budget: float | None,
    ) -> dict:
        prompt = f"""
You are SPOT AI's travel budget calculator.

Destination: {destination}
Start date: {start_date or 'not provided'}
End date: {end_date or 'not provided'}
Travellers: {travellers}
Target budget: {target_budget if target_budget is not None else 'not provided'}

Estimate a realistic approximate trip budget.

Return ONLY:
Total: <number> INR
Transport: <number> INR
Stay: <number> INR
Food: <number> INR
Activities: <number> INR
Other: <number> INR
Note: <one short sentence>

Rules:
- Do not greet the user.
- Do not ask questions.
- Do not request more information.
- Do not invent live prices.
- Keep the estimate approximate.
"""

        try:
            response = ask_spot(prompt)
            parsed = {"currency": "INR", "approximate": True}
            for line in response.splitlines():
                if ":" not in line:
                    continue
                key, value = line.split(":", 1)
                key = key.strip().lower()
                value = value.strip()
                if key in {"total", "transport", "stay", "food", "activities", "other"}:
                    numbers = re.findall(r"[0-9][0-9,]*", value)
                    if numbers:
                        parsed[key] = int(numbers[0].replace(",", ""))
                elif key == "note":
                    parsed["note"] = value
            return parsed
        except Exception:
            return {
                "currency": "INR",
                "approximate": True,
                "note": "A rough estimate could not be generated right now.",
            }
