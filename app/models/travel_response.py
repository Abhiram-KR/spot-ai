from dataclasses import dataclass
from typing import List


@dataclass
class TravelResponse:

    title: str

    summary: str

    places: List

    weather: object = None

    wiki: object = None

    budget: object = None

    recommendation: str = ""