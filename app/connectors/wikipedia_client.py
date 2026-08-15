import requests
from app.adapters.wiki_adapter import wikipedia_to_summary
from urllib.parse import quote


class WikipediaClient:

    BASE_URL = "https://en.wikipedia.org/api/rest_v1/page/summary"
    MEDIA_URL = "https://en.wikipedia.org/api/rest_v1/page/media"
    MAX_IMAGES = 4

    def get_summary(self, place_name: str):

        url = f"{self.BASE_URL}/{quote(place_name)}"

        try:
            response = requests.get(url, timeout=15, headers=self._headers())
        except requests.RequestException:
            return None

        if response.status_code != 200:
            return None

        summary = wikipedia_to_summary(response.json())
        summary.images = self._get_images(place_name, summary.image)
        summary.image = summary.images[0] if summary.images else None
        return summary

    def _get_images(self, place_name: str, primary_image: str | None) -> list[str]:
        """Return image URLs supplied by the matching Wikipedia article only."""
        images = [primary_image] if primary_image else []

        try:
            response = requests.get(
                f"{self.MEDIA_URL}/{quote(place_name)}",
                timeout=15,
                headers=self._headers(),
            )
            response.raise_for_status()
        except requests.RequestException:
            return images

        for item in response.json().get("items", []):
            # Media responses can also contain audio, video, and SVG diagrams.
            if item.get("type") != "BITMAP":
                continue
            source = (item.get("original") or item.get("thumbnail") or {}).get("source")
            if source and source not in images:
                images.append(source)
            if len(images) >= self.MAX_IMAGES:
                break

        return images

    @staticmethod
    def _headers() -> dict:
        return {"User-Agent": "SPOT AI/1.0 (Wikipedia image client)"}
