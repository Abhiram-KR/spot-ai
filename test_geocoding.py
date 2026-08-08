from app.connectors.geocoding_client import GeocodingClient

client = GeocodingClient()

result = client.get_coordinates("Mysore")

print(result)