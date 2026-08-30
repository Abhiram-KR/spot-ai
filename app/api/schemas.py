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
    places: List[PlaceSchema] = []
    answer: Optional[str] = None
    safety_tips: Optional[str] = None
    weather: Optional[object] = None
    image: Optional[str] = None  # For place info images
    highlights: Optional[List[str]] = None  # For place highlights
    best_time: Optional[str] = None  # For place info
    calendar: Optional[dict] = None
    budget: Optional[dict] = None
    image_carousel: Optional[List[str]] = None
    map_data: Optional[dict] = None
    live_info: Optional[dict] = None
    predefined_info: Optional[dict] = None


class ApiResponseSchema(BaseModel):
    success: bool
    type: str  # 'travel_search', 'conversation', 'place_info', 'weather', 'error'
    query: str
    response: Optional[TravelResponseSchema] = None
    message: Optional[str] = None
