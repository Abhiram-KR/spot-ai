from app.services.travel_summary import TravelSummaryService

from app.models.place import Place
from app.models.weather import Weather
from app.models.wiki import WikiSummary

place = Place(
    id="1",
    name="Mysore Palace",
    category="tourist_attraction",
    address="Mysore",
    latitude=12.305,
    longitude=76.655
)

weather = Weather(
    temperature=24.6,
    feels_like=25,
    humidity=75,
    weather="Clouds",
    description="overcast clouds",
    wind_speed=6.2
)

wiki = WikiSummary(
    title="Mysore Palace",
    description="Historic Palace",
    summary="Mysore Palace is one of India's most famous royal palaces...",
    image=""
)

summary = TravelSummaryService().generate(
    place,
    weather,
    wiki
)

print(summary)