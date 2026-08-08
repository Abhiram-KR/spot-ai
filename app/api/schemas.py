from pydantic import BaseModel
from typing import List, Optional


class PlaceSchema(BaseModel):
    name: str
    address: str
    latitude: float
    longitude: float
    rating: Optional[float] = None
    phone: Optional[str] = None
    website: Optional[str] = None
    image: Optional[str] = None


class TravelResponseSchema(BaseModel):
    title: str
    summary: str
    places: List[PlaceSchema]


class ApiResponseSchema(BaseModel):
    success: bool
    type: str
    query: str
    response: TravelResponseSchema