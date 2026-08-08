from dataclasses import dataclass
from typing import Optional

from app.models.place import Place
from app.models.weather import Weather


@dataclass
class TravelPlace:

    place: Place

    weather: Optional[Weather] = None

    description: Optional[str] = None

    image: Optional[str] = None

    video: Optional[str] = None

    budget: Optional[str] = None

    safety: Optional[str] = None

    recommendation: Optional[str] = None