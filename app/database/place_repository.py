"""Read curated destination records from Firestore, with a local-dev fallback."""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any

from app.database.firebase import get_firestore_client


class PlaceRepository:
    """Fetch a predefined place record without making location info depend on it."""

    def __init__(self, collection: str = "places"):
        self.collection = collection
        self.local_source = Path(__file__).resolve().parents[2] / "data" / "places.json"

    def find(self, place_name: str) -> dict[str, Any] | None:
        """Return the Firestore record first; use the checked-in export for local runs."""
        record = self._find_in_firestore(place_name)
        return record or self._find_in_local_export(place_name)

    def _find_in_firestore(self, place_name: str) -> dict[str, Any] | None:
        try:
            database = get_firestore_client()
            collection = database.collection(self.collection)
            document = collection.document(self._slug(place_name)).get()
            if document.exists:
                return document.to_dict()

            matches = collection.where("name", "==", place_name).limit(1).stream()
            match = next(matches, None)
            return match.to_dict() if match else None
        except Exception:
            # A missing credential or a temporary database outage must not break location info.
            return None

    def _find_in_local_export(self, place_name: str) -> dict[str, Any] | None:
        try:
            with self.local_source.open(encoding="utf-8") as source:
                payload = json.load(source)
        except (OSError, json.JSONDecodeError):
            return None

        records = payload.values() if isinstance(payload, dict) else payload
        wanted = self._normalise(place_name)
        for record in records:
            if isinstance(record, dict) and self._normalise(record.get("name", "")) == wanted:
                return record
        return None

    @staticmethod
    def _normalise(value: str) -> str:
        return re.sub(r"[^a-z0-9]+", " ", value.lower()).strip()

    @classmethod
    def _slug(cls, value: str) -> str:
        return cls._normalise(value).replace(" ", "_")
