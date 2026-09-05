"""Live, source-labelled enrichment for a curated destination."""

from __future__ import annotations

from math import asin, cos, radians, sin, sqrt
from urllib.parse import quote_plus

from app.connectors.places_client import PlacesClient
from app.connectors.weather_client import WeatherClient
from app.connectors.youtube_client import YouTubeClient
from app.config import GEOAPIFY_API_KEY, OPENWEATHER_API_KEY
import wikipedia
import re


class LocationEnrichmentService:
    """Collect live information; failed providers simply leave their field unavailable."""

    NEARBY_CATEGORIES = {
        "places_to_visit": "tourism.sights",
        "hotels": "accommodation.hotel",
        "restaurants": "catering.restaurant",
        "petrol_stations": "service.vehicle.fuel",
    }

    def __init__(self):
        self.weather_client = WeatherClient()
        self.places_client = PlacesClient()
        self.youtube_client = YouTubeClient()

    def get_live_info(self, name: str, latitude: float | None, longitude: float | None) -> dict:
        video_query = quote_plus(f"{name} travel guide")
        
        # Fetch youtube IDs
        videos = self.youtube_client.get_destination_videos(name)
        
        try:
            page = wikipedia.page(name, auto_suggest=True)
            
            # Helper to split text into sentences
            def get_sentences(text, count):
                if not text: return ""
                sentences = re.split(r'(?<=[.!?])\s+', text.strip())
                return " ".join(sentences[:count])
                
            intro_text = get_sentences(page.summary, 10)
            
            attractions_text = ""
            for sec in ["Tourism", "Attractions", "Landmarks", "Places of interest"]:
                sec_text = page.section(sec)
                if sec_text:
                    attractions_text = get_sentences(sec_text, 5)
                    break
                    
            summary_text = ""
            for sec in ["Geography", "History", "Culture"]:
                sec_text = page.section(sec)
                if sec_text:
                    summary_text = get_sentences(sec_text, 5)
                    break
                    
            if not attractions_text or not summary_text:
                full_body = re.sub(r'==.*?==', '', page.content.replace(page.summary, '')).strip()
                body_sentences = re.split(r'(?<=[.!?])\s+', full_body)
                if not attractions_text:
                    attractions_text = " ".join(body_sentences[:5])
                    body_sentences = body_sentences[5:]
                if not summary_text:
                    summary_text = " ".join(body_sentences[:5])
            
            def bold_important(text):
                return re.sub(r'([A-Z][a-z]+(?:\s+[A-Z][a-z]+)+)', r'<b>\1</b>', text)
                
            html_desc = f"<b>Introduction:</b><br/>{bold_important(intro_text)}<br/><br/>"
            html_desc += f"<b>Attractions:</b><br/>{bold_important(attractions_text)}<br/><br/>"
            html_desc += f"<b>Overview & History:</b><br/>{bold_important(summary_text)}"
            
            bolded_wiki = html_desc
        except Exception as e:
            bolded_wiki = None

        info = {
            "source": "SPOT AI live enrichment",
            "current_rating": None,
            "rating_note": "Live ratings require a ratings provider and are not configured.",
            "distance_note": "Nearby distances are estimated from the destination centre.",
            "budget_note": "Ask SPOT AI for a budget using your dates, travellers, and starting city.",
            "weather": None,
            "nearby": {key: [] for key in self.NEARBY_CATEGORIES},
            "travel_guide_video_url": f"https://www.youtube.com/results?search_query={video_query}",
            "youtube_guide_id": videos.get("guide_id"),
            "youtube_short_id": videos.get("short_id"),
            "wikipedia_summary": bolded_wiki
        }
        if latitude is None or longitude is None:
            return info

        if OPENWEATHER_API_KEY:
            try:
                weather = self.weather_client.get_weather(latitude, longitude)
                info["weather"] = {
                    "temperature_c": weather.temperature,
                    "feels_like_c": weather.feels_like,
                    "condition": weather.description,
                    "humidity_percent": weather.humidity,
                    "wind_speed_mps": weather.wind_speed,
                }
            except Exception:
                pass

        if GEOAPIFY_API_KEY:
            for key, category in self.NEARBY_CATEGORIES.items():
                try:
                    places = self.places_client.search_places(category, latitude, longitude, radius=5000, limit=3)
                    info["nearby"][key] = [
                        self._place_summary(place, latitude, longitude) for place in places
                    ]
                except Exception:
                    pass
        return info

    @staticmethod
    def _place_summary(place, origin_lat: float, origin_lon: float) -> dict:
        distance = LocationEnrichmentService._distance_km(
            origin_lat, origin_lon, place.latitude, place.longitude
        )
        return {
            "name": place.name,
            "category": place.category,
            "address": place.address,
            "distance_km": round(distance, 1),
            "open_now": None,
            "visiting_hours": place.opening_hours,
            "phone": place.phone,
            "website": place.website,
            "map_url": f"https://www.google.com/maps/search/?api=1&query={place.latitude},{place.longitude}",
        }

    @staticmethod
    def _distance_km(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
        radius_km = 6371.0
        lat_delta, lon_delta = radians(lat2 - lat1), radians(lon2 - lon1)
        value = sin(lat_delta / 2) ** 2 + cos(radians(lat1)) * cos(radians(lat2)) * sin(lon_delta / 2) ** 2
        return 2 * radius_km * asin(sqrt(value))
