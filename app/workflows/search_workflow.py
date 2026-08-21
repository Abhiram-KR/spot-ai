from app.connectors.geocoding_client import GeocodingClient
from app.connectors.places_client import PlacesClient
from app.connectors.weather_client import WeatherClient
from app.services.category_mapper import map_category
from app.models.travel_response import TravelResponse
from app.services.response_generator import ResponseGenerator, clean_response_text


class SearchWorkflow:

    def __init__(self):
        self.geocoder = GeocodingClient()
        self.places = PlacesClient()
        self.weather_client = WeatherClient()
        self.response_gen = ResponseGenerator()

    def execute(self, location: str, category: str, user_query: str = None):

        # Convert category
        mapped_category = map_category(category)

        if mapped_category is None:
            answer = clean_response_text(
                self.response_gen.generate_conversational_response(
                    f"What can you tell me about {category} in {location}?"
                )
            )
            return TravelResponse(
                title="",
                summary="",
                places=[],
                answer=answer
            )

        # Get coordinates
        try:
            coordinates = self.geocoder.get_coordinates(location)
        except Exception as e:
            answer = clean_response_text(
                self.response_gen.generate_conversational_response(
                    f"I'm looking for {category} in {location} but I can't find the location."
                )
            )
            return TravelResponse(
                title="",
                summary="",
                places=[],
                answer=answer
            )

        if coordinates is None:
            answer = clean_response_text(
                self.response_gen.generate_conversational_response(
                    f"I'm looking for {category} near {location}"
                )
            )
            return TravelResponse(
                title="",
                summary="",
                places=[],
                answer=answer
            )

        # Search places
        try:
            places = self.places.search_places(
                category=mapped_category,
                latitude=coordinates["latitude"],
                longitude=coordinates["longitude"]
            )
        except Exception as e:
            answer = clean_response_text(
                self.response_gen.generate_conversational_response(
                    f"I couldn't find {category} near {location}. Try a different location?"
                )
            )
            return TravelResponse(
                title="",
                summary="",
                places=[],
                answer=answer
            )

        # Generate natural response for travel search
        try:
            answer = clean_response_text(
                self.response_gen.generate_travel_response(
                    location, category, places if places else [], user_query or ""
                )
            )
        except Exception as e:
            answer = f"Found {len(places) if places else 0} {category} near {location}."

        # Get weather for the location
        try:
            weather_response = clean_response_text(
                self.response_gen.generate_weather_response(
                    location,
                    coordinates["latitude"],
                    coordinates["longitude"]
                )
            )
        except Exception:
            weather_response = None

        # Get safety tips
        try:
            safety_tips = clean_response_text(
                self.response_gen.generate_safety_response(location)
            )
        except Exception:
            safety_tips = f"Stay safe while exploring {location}. Follow local guidelines and emergency procedures."

        # Return a TravelResponse object for API mapping
        return TravelResponse(
            title=f"{category.title()} in {location}",
            summary=answer,
            places=places if places else [],
            weather=weather_response,
            safety_tips=safety_tips,
            answer=answer
        )
