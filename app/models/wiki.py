from dataclasses import dataclass


@dataclass
class WikiSummary:

    title: str

    description: str

    summary: str

    image: str | None = None