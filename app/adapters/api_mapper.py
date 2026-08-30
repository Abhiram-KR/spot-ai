from app.api.schemas import (
    PlaceSchema,
    TravelResponseSchema,
    ApiResponseSchema
)
from app.services.response_generator import clean_response_text


def build_api_response(query, travel_response):
    """Build API response with flexible parsing - checks for answer field first"""
    
    # Keep Markdown in the primary answer so urgent weather warnings can be bold.
    answer = travel_response.answer if travel_response.answer else None
    summary = clean_response_text(travel_response.summary) if travel_response.summary else ""
    image = getattr(travel_response, 'image', None)
    weather_text = clean_response_text(travel_response.weather) if travel_response.weather else None
    safety_text = clean_response_text(travel_response.safety_tips) if travel_response.safety_tips else None
    highlights = getattr(travel_response, 'highlights', None)
    best_time = getattr(travel_response, 'best_time', None)

    places = []
    if travel_response.places:
        for place in travel_response.places:
            places.append(
                PlaceSchema(
                    name=place.name,
                    address=place.address,
                    latitude=place.latitude,
                    longitude=place.longitude,
                    rating=getattr(place, 'rating', None),
                    phone=getattr(place, 'phone', None),
                    website=getattr(place, 'website', None),
                    image=getattr(place, 'image', None)
                )
            )

    response_type = "conversation"
    if travel_response.title.lower().startswith("weather in "):
        response_type = "weather"
    elif travel_response.places:
        response_type = "travel_search"
    elif image or getattr(travel_response, 'live_info', None):
        response_type = "place_info"

    return ApiResponseSchema(
        success=True,
        type=response_type,
        query=query,
        response=TravelResponseSchema(
            title=travel_response.title,
            summary=summary or travel_response.summary,
            places=places,
            answer=answer,
            safety_tips=safety_text,
            weather=weather_text,
            image=image,
            highlights=highlights,
            best_time=best_time,
            calendar=getattr(travel_response, 'calendar', None),
            budget=getattr(travel_response, 'budget', None),
            image_carousel=getattr(travel_response, 'image_carousel', None),
            map_data=getattr(travel_response, 'map_data', None),
            live_info=getattr(travel_response, 'live_info', None),
            predefined_info=getattr(travel_response, 'predefined_info', None)
        )
    )
