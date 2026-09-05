from dataclasses import dataclass
from typing import Optional


@dataclass
class WikiSummary:

    title: str

    description: str

    summary: str

    latitude: Optional[float] = None
    longitude: Optional[float] = None
    article_url: Optional[str] = None
