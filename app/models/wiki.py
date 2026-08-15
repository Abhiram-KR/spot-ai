from dataclasses import dataclass
from typing import Optional


@dataclass
class WikiSummary:

    title: str

    description: str

    summary: str

    image: Optional[str] = None