from __future__ import annotations

import requests

from app.config import GEOAPIFY_API_KEY


class RoutingClient:
    BASE_URL = "https://api.geoapify.com/v1/routing"

    def route(
        self,
        origin_lat: float,
        origin_lon: float,
        destination_lat: float,
        destination_lon: float,
        mode: str = "drive",
        traffic: str = "approximated",
    ) -> dict:
        params = {
            "waypoints": (
                f"{origin_lat},{origin_lon}|"
                f"{destination_lat},{destination_lon}"
            ),
            "mode": mode,
            "traffic": traffic,
            "format": "json",
            "units": "metric",
            "apiKey": GEOAPIFY_API_KEY,
        }

        response = requests.get(self.BASE_URL, params=params, timeout=15)
        response.raise_for_status()
        payload = response.json()

        results = payload.get("results") or []
        if not results:
            return {}

        route = results[0]
        return {
            "distance_km": round(float(route.get("distance", 0)) / 1000, 1),
            "duration_minutes": round(float(route.get("time", 0)) / 60, 0),
            "mode": mode,
            "traffic": traffic,
        }
