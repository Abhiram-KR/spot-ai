from dataclasses import dataclass, field
from typing import List, Optional


@dataclass
class TravelResponse:

    title: str

    summary: str

    places: List = field(default_factory=list)

    weather: Optional[object] = None

    wiki: Optional[object] = None

    budget: Optional[object] = None

    recommendation: str = ""
    
    answer: Optional[str] = None
    
    safety_tips: Optional[str] = None
    
    image: Optional[str] = None  # For Wikipedia place images
    
    highlights: Optional[List[str]] = None  # For place highlights
    
    best_time: Optional[str] = None  # For best time to visit

    calendar: Optional[dict] = None

    image_carousel: Optional[List[str]] = None  # Wikipedia article images

    map_data: Optional[dict] = None

    live_info: Optional[dict] = None

    predefined_info: Optional[dict] = None
