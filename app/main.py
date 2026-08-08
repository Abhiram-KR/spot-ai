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

    result = spot.process(request.query)

    if isinstance(result, TravelResponse):
        return build_api_response(request.query, result)

    return result