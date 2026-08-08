import requests
from app.adapters.wiki_adapter import wikipedia_to_summary
from urllib.parse import quote


class WikipediaClient:

    BASE_URL = "https://en.wikipedia.org/api/rest_v1/page/summary"

    def get_summary(self, place_name: str):

        url = f"{self.BASE_URL}/{quote(place_name)}"

        response = requests.get(
            url,
            timeout=15,
            headers={
                "User-Agent": "SPOT AI/1.0"
            }
        )

        if response.status_code != 200:
            return None

        return wikipedia_to_summary(
            response.json()
        )