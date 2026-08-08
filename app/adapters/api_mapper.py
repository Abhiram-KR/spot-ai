from app.api.schemas import (
    PlaceSchema,
    TravelResponseSchema,
    ApiResponseSchema
)


def build_api_response(query, travel_response):

    places = []

    for place in travel_response.places:

        places.append(

            PlaceSchema(
                name=place.name,
                address=place.address,
                latitude=place.latitude,
                longitude=place.longitude,
                rating=place.rating,
                phone=place.phone,
                website=place.website,
                image=place.image
            )

        )

    return ApiResponseSchema(

        success=True,

        type="travel_search",

        query=query,

        response=TravelResponseSchema(

            title=travel_response.title,

            summary=travel_response.summary,

            places=places

        )

    )