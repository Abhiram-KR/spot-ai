import requests
from app.adapters.wiki_adapter import wikipedia_to_summary
from urllib.parse import quote


class WikipediaClient:

    BASE_URL = "https://en.wikipedia.org/api/rest_v1/page/summary"

    def get_summary(self, place_name: str):

        url = f"{self.BASE_URL}/{quote(place_name)}"

        try:
            response = requests.get(url, timeout=15, headers=self._headers())
        except requests.RequestException:
            return None

        if response.status_code != 200:
            return None

        return wikipedia_to_summary(response.json())

    @staticmethod
    def _headers() -> dict:
        return {"User-Agent": "SPOT AI/1.0 (place information client)"}
