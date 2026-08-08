import requests

from app.config import GEOAPIFY_API_KEY


BASE_URL = "https://api.geoapify.com/v2/places"


class PlacesClient:

    def search_places(
        self,
        category: str,
        latitude: float,
        longitude: float,
        radius: int = 5000,
        limit: int = 10,
    ):

        params = {
            "categories": category,
            "filter": f"circle:{longitude},{latitude},{radius}",
            "limit": limit,
            "apiKey": GEOAPIFY_API_KEY,
        }

        response = requests.get(
            BASE_URL,
            params=params,
            timeout=15,
        )

        response.raise_for_status()

        from app.connectors.place_adapter import geoapify_to_place
        data = response.json()

        places = []

        for feature in data["features"]:

            places.append(
                geoapify_to_place(feature)
            )

        return places