from __future__ import annotations

from app.connectors.geocoding_client import GeocodingClient
from app.connectors.routing_client import RoutingClient
from app.database.place_repository import PlaceRepository
from app.services.destination_ai_service import DestinationAIService
from app.services.location_enrichment_service import LocationEnrichmentService


ALLOWED_PLACE_CATEGORIES = {
    "tourism",
    "tourist_attraction",
    "tourism.attraction",
    "entertainment",
    "leisure",
    "natural",
    "national_park",
    "park",
    "museum",
    "viewpoint",
    "beach",
    "water",
}


class DestinationService:
    def __init__(self):
        self.place_repository = PlaceRepository()
        self.enrichment = LocationEnrichmentService()
        self.geocoder = GeocodingClient()
        self.routing = RoutingClient()
        self.ai = DestinationAIService()

    def build(
        self,
        destination: str,
        origin: str | None = None,
        start_date: str | None = None,
        end_date: str | None = None,
        travellers: int = 1,
        budget: float | None = None,
        categories: list[str] | None = None,
    ) -> dict:
        curated = self.place_repository.find(destination)
        if curated is None:
            raise ValueError(f"Destination '{destination}' was not found in the places database.")

        coords = curated.get("geoPoint") or curated.get("location") or {}
        latitude = coords.get("latitude")
        longitude = coords.get("longitude")

        live_info = self.enrichment.get_live_info(destination, latitude, longitude)
        nearby = live_info.get("nearby", {})

        nearby_places = self._filter_nearby_places(nearby.get("places_to_visit", []))
        hotels = nearby.get("hotels", [])
        restaurants = nearby.get("restaurants", [])
        gas_stations = nearby.get("petrol_stations", [])

        distance = None
        if origin and latitude is not None and longitude is not None:
            try:
                origin_coords = self.geocoder.get_coordinates(origin)
                if origin_coords:
                    distance = self.routing.route(
                        origin_coords["latitude"],
                        origin_coords["longitude"],
                        latitude,
                        longitude,
                    )
                    distance["origin"] = origin
                    distance["destination"] = destination
            except Exception:
                distance = None

        if distance is None and origin and latitude is not None and longitude is not None:
            distance = {
                "origin": origin,
                "destination": destination,
                "distance_km": None,
                "duration_minutes": None,
                "note": "Road distance is temporarily unavailable.",
            }

        recommendations = self.ai.recommendations(
            destination,
            categories or [],
            nearby_places,
            hotels,
            restaurants,
        )
        budget_estimate = self.ai.budget_estimate(
            destination,
            start_date,
            end_date,
            travellers,
            budget,
        )

        visiting_hours = []
        for group_name, items in (
            ("places", nearby_places),
            ("hotels", hotels),
            ("restaurants", restaurants),
            ("gasStations", gas_stations),
        ):
            for item in items:
                if item.get("visiting_hours"):
                    visiting_hours.append(
                        {"name": item.get("name"), "type": group_name, "hours": item.get("visiting_hours")}
                    )

        return {
            "destination": curated,
            "weather": live_info.get("weather"),
            "nearbyPlaces": nearby_places,
            "hotels": hotels,
            "restaurants": restaurants,
            "gasStations": gas_stations,
            "visitingHours": visiting_hours,
            "distance": distance,
            "budgetEstimate": budget_estimate,
            "recommendations": recommendations,
            "source": {
                "destination": "Firestore places",
                "nearby": "Geoapify Places API",
                "distance": "Geoapify Routing API",
                "budgetAndRecommendations": "SPOT AI",
            },
        }

    @staticmethod
    def _filter_nearby_places(places: list[dict]) -> list[dict]:
        """Keep destination attractions, excluding non-tourism place categories."""
        def is_allowed(place: dict) -> bool:
            category = str(place.get("category") or "").strip().lower()
            return any(
                category == allowed or category.startswith(f"{allowed}.")
                for allowed in ALLOWED_PLACE_CATEGORIES
            )

        return [place for place in places if is_allowed(place)]
