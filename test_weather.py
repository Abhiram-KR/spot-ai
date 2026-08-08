from app.connectors.weather_client import WeatherClient

client = WeatherClient()

weather = client.get_weather(
    latitude=12.2958,
    longitude=76.6394
)

print(weather)