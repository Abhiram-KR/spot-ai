import requests

from app.config import PIXABAY_API_KEY


class PixabayClient:
    """Fetch destination photos from Pixabay's image search API."""

    SEARCH_URL = "https://pixabay.com/api/"
    MAX_IMAGES = 5

    def search_images(self, place_name: str, limit: int = 5) -> list[str]:
        if not PIXABAY_API_KEY or not place_name:
            return []

        try:
            response = requests.get(
                self.SEARCH_URL,
                params={
                    "key": PIXABAY_API_KEY,
                    "q": f"{place_name} travel destination",
                    "image_type": "photo",
                    "orientation": "horizontal",
                    "safesearch": "true",
                    "per_page": max(10, limit), # Fetch a few more to filter out duplicates effectively
                },
                timeout=10,
            )
            response.raise_for_status()
            hits = response.json().get("hits", [])
        except (requests.RequestException, ValueError):
            return []

        images = []
        for hit in hits:
            image_url = hit.get("largeImageURL") or hit.get("webformatURL")
            if image_url and image_url not in images:
                images.append(image_url)
        return images[:limit]