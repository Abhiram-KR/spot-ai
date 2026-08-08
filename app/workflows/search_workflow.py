from app.connectors.geocoding_client import GeocodingClient
from app.connectors.places_client import PlacesClient
from app.services.category_mapper import map_category
from app.models.travel_response import TravelResponse

class SearchWorkflow:

    def __init__(self):
        self.geocoder = GeocodingClient()
        self.places = PlacesClient()

    def execute(self, location: str, category: str, user_query: str = None):

        # Convert category
        mapped_category = map_category(category)

        if mapped_category is None:
            return {
                "success": False,
                "message": f"Unsupported category: {category}"
            }

        # Get coordinates
        coordinates = self.geocoder.get_coordinates(location)

        if coordinates is None:
            return {
                "success": False,
                "message": f"Location '{location}' not found."
            }

        # Search places
        places = self.places.search_places(
            category=mapped_category,
            latitude=coordinates["latitude"],
            longitude=coordinates["longitude"]
        )

        # Return a TravelResponse object for API mapping
        return TravelResponse(
            title=f"{category.title()} near {location}",
            summary=f"I found {len(places)} results.",
            places=places
        )