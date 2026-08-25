"""Import places from JSON into a Firestore collection.

Usage:
    python -m app.database.import_places C:\path\to\places.json
"""

from __future__ import annotations

import argparse
import json
import math
import re
from pathlib import Path
from typing import Any

from app.database.firebase import get_firestore_client

DEFAULT_SOURCE = Path(__file__).resolve().parents[1] / "data" / "places.json"


def _get_places(payload: Any) -> list[dict[str, Any]]:
    if isinstance(payload, list):
        places = payload
    elif isinstance(payload, dict):
        places = payload.get("places", payload.get("data"))
        # The current data export is keyed by place ID, e.g.
        # {"tirupati": {"placeId": "tirupati", ...}}.
        if places is None and all(isinstance(item, dict) for item in payload.values()):
            places = list(payload.values())
    else:
        places = None

    if not isinstance(places, list) or not all(isinstance(item, dict) for item in places):
        raise ValueError(
            "Expected a JSON array, a 'places'/'data' array, or an object keyed by place ID."
        )
    return places


def _firestore_value(value: Any) -> Any:
    """Convert JSON values into values Firestore accepts."""
    if isinstance(value, float) and not math.isfinite(value):
        return None
    if isinstance(value, dict):
        return {str(key): _firestore_value(item) for key, item in value.items()}
    if isinstance(value, list):
        return [_firestore_value(item) for item in value]
    return value


def _document_id(place: dict[str, Any], index: int) -> str:
    for field in ("id", "place_id", "placeId"):
        value = place.get(field)
        if value not in (None, ""):
            return str(value).replace("/", "_")

    name = str(place.get("name", "place")).strip().lower()
    slug = re.sub(r"[^a-z0-9]+", "-", name).strip("-") or "place"
    return f"{slug}-{index}"


def import_places(source: Path, collection_name: str = "places") -> int:
    """Upsert every place in *source* and return the number imported."""
    with source.open("r", encoding="utf-8") as file:
        places = _get_places(json.load(file))

    database = get_firestore_client()
    batch = database.batch()
    imported = 0

    # Firestore accepts a maximum of 500 writes in one batch.
    for index, place in enumerate(places, start=1):
        document = database.collection(collection_name).document(_document_id(place, index))
        batch.set(document, _firestore_value(place), merge=True)
        imported += 1

        if imported % 500 == 0:
            batch.commit()
            batch = database.batch()

    if imported % 500:
        batch.commit()
    return imported


def main() -> None:
    parser = argparse.ArgumentParser(description="Import places JSON into Firestore.")
    parser.add_argument("source", nargs="?", type=Path, default=DEFAULT_SOURCE)
    parser.add_argument("--collection", default="places")
    args = parser.parse_args()

    count = import_places(args.source, args.collection)
    print(f"Imported {count} place(s) into Firestore collection '{args.collection}'.")


if __name__ == "__main__":
    main()
