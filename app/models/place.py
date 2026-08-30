from dataclasses import dataclass
from typing import Optional


@dataclass
class Place:

    id: str

    name: str

    category: str

    address: str

    latitude: float

    longitude: float

    rating: Optional[float] = None

    phone: Optional[str] = None

    website: Optional[str] = None

    image: Optional[str] = None

    description: Optional[str] = None

    opening_hours: Optional[str] = None

    favorite: bool = False
