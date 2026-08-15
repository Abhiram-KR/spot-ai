from fastapi import FastAPI
from pydantic import BaseModel
from app.adapters.api_mapper import build_api_response
from app.api.schemas import ApiResponseSchema
from app.core.orchestrator import SpotCore
from app.models.travel_response import TravelResponse


app = FastAPI(
    title="SPOT AI",
    version="1.0"
)

spot = SpotCore()


class SearchRequest(BaseModel):
    query: str


@app.get("/")
def home():

    return {
        "message": "SPOT AI Backend Running"
    }


@app.post(
    "/search",
    response_model=ApiResponseSchema
)
def search(request: SearchRequest):
    try:
        result = spot.process(request.query)

        # Ensure we always get a TravelResponse object
        if isinstance(result, TravelResponse):
            return build_api_response(request.query, result)

        # If it's a dict (error response), return it as an error
        if isinstance(result, dict):
            return ApiResponseSchema(
                success=False,
                type="error",
                query=request.query,
                message=result.get("message", "An error occurred")
            )

        # Fallback: wrap result in TravelResponse
        return build_api_response(request.query, TravelResponse(
            title="Response",
            summary=str(result),
            places=[],
            answer=str(result)
        ))
    except Exception as e:
        # Handle any unexpected errors gracefully
        return ApiResponseSchema(
            success=False,
            type="error",
            query=request.query,
            message=f"Server error: {str(e)}"
        )
