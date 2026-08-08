import requests

from app.config import OPENWEATHER_API_KEY


class WeatherClient:

    BASE_URL = "https://api.openweathermap.org/data/2.5/weather"

    def get_weather(self, latitude: float, longitude: float):

        params = {
            "lat": latitude,
            "lon": longitude,
            "appid": OPENWEATHER_API_KEY,
            "units": "metric"
        }

        response = requests.get(
            self.BASE_URL,
            params=params,
            timeout=15
        )

        response.raise_for_status()

        from app.connectors.weather_adapter import openweather_to_weather
        weather = openweather_to_weather(
            response.json()
        )

        return weather