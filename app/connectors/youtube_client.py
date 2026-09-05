import requests
from app.config import YOUTUBE_API_KEY

class YouTubeClient:
    """Client to fetch YouTube videos for a destination."""

    SEARCH_URL = "https://www.googleapis.com/youtube/v3/search"

    def __init__(self):
        self.api_key = YOUTUBE_API_KEY

    def get_destination_videos(self, place_name: str) -> dict:
        """
        Fetches one travel guide video and one short video.
        Returns a dict: {"guide_id": str | None, "short_id": str | None}
        """
        if not self.api_key:
            return {"guide_id": None, "short_id": None}

        guide_id = self._search_video(f"{place_name} travel guide top places to visit")
        
        # Adding #shorts and requesting short duration usually fetches Shorts
        short_id = self._search_video(f"{place_name} #shorts", duration="short")

        return {
            "guide_id": guide_id,
            "short_id": short_id
        }

    def _search_video(self, query: str, duration: str = "any") -> str | None:
        try:
            response = requests.get(
                self.SEARCH_URL,
                params={
                    "key": self.api_key,
                    "q": query,
                    "part": "snippet",
                    "type": "video",
                    "maxResults": 1,
                    "videoDuration": duration,
                },
                timeout=10,
            )
            response.raise_for_status()
            items = response.json().get("items", [])
            if items:
                return items[0].get("id", {}).get("videoId")
        except Exception:
            pass
        return None
