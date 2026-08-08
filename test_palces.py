from app.connectors.places_client import PlacesClient

client = PlacesClient()

places = client.search_places(
    category="accommodation.hotel",
    latitude=12.2958, 
    longitude=76.6394
)

for place in places:

    print(place)