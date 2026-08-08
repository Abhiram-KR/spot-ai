from pydantic import BaseModel

class Place(BaseModel):
    name: str
    latitude: float
    longitude: float

class SearchResponse(BaseModel):
    places: list[Place]