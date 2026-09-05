"""Read curated destination records from Firestore."""

from __future__ import annotations

import re
from typing import Any

from app.database.firebase import get_firestore_client


class PlaceRepository:
    """Fetch a predefined place record without making location info depend on it."""

    def __init__(self, collection: str = "places"):
        self.collection = collection

    def find(self, place_name: str) -> dict[str, Any] | None:
        """Return the matching Firestore record, when available."""
        return self._find_in_firestore(place_name)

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

    @staticmethod
    def _normalise(value: str) -> str:
        return re.sub(r"[^a-z0-9]+", " ", value.lower()).strip()

    @classmethod
    def _slug(cls, value: str) -> str:
        return cls._normalise(value).replace(" ", "_")
