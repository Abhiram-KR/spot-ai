from dataclasses import dataclass
from typing import List, Optional


@dataclass
class WikiSummary:

    title: str

    description: str

    summary: str

    image: Optional[str] = None
    images: List[str] = None
    latitude: Optional[float] = None
    longitude: Optional[float] = None
    article_url: Optional[str] = None

    def __post_init__(self):
        # Do not share a mutable list between Wikipedia results.
        if self.images is None:
            self.images = []
