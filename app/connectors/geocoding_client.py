import requests

from app.config import GEOAPIFY_API_KEY


class GeocodingClient:

    BASE_URL = "https://api.geoapify.com/v1/geocode/search"

    def get_coordinates(self, location: str):

        params = {
            "text": location,
            "apiKey": GEOAPIFY_API_KEY
        }

        response = requests.get(
            self.BASE_URL,
            params=params,
            timeout=15
        )

        response.raise_for_status()

        data = response.json()

        if not data["features"]:
            return None

        coordinates = data["features"][0]["geometry"]["coordinates"]

        return {
            "longitude": coordinates[0],
            "latitude": coordinates[1]
        }