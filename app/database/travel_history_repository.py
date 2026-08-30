"""Firestore persistence for user travel history."""

from __future__ import annotations

from typing import Any

from firebase_admin import firestore

from app.database.firebase import get_firestore_client


class TravelHistoryRepository:
    """CRUD operations for the travel_history collection."""

    def __init__(self, collection: str = "travel_history"):
        self.collection = collection

    def create(self, *, user_id: str, data: dict[str, Any]) -> str:
        database = get_firestore_client()
        reference = database.collection(self.collection).document()
        payload = dict(data)
        payload["userId"] = user_id
        payload["createdAt"] = firestore.SERVER_TIMESTAMP
        payload["updatedAt"] = firestore.SERVER_TIMESTAMP
        reference.set(payload)
        return reference.id

    def list(self, *, user_id: str, limit: int = 50) -> list[dict[str, Any]]:
        database = get_firestore_client()
        query = (
            database.collection(self.collection)
            .where("userId", "==", user_id)
            .limit(limit)
        )

        histories: list[dict[str, Any]] = []
        for document in query.stream():
            item = document.to_dict() or {}
            item["historyId"] = document.id
            for key in ("createdAt", "updatedAt"):
                value = item.get(key)
                if value is not None and hasattr(value, "isoformat"):
                    item[key] = value.isoformat()
            histories.append(item)

        histories.sort(
            key=lambda item: item.get("updatedAt", ""),
            reverse=True,
        )
        return histories

    def get(self, *, user_id: str, history_id: str) -> dict[str, Any] | None:
        database = get_firestore_client()
        reference = database.collection(self.collection).document(history_id)
        snapshot = reference.get()
        if not snapshot.exists:
            return None

        item = snapshot.to_dict() or {}
        if item.get("userId") != user_id:
            return None

        item["historyId"] = snapshot.id
        self._serialise_timestamps(item)
        return item

    def update(self, *, user_id: str, history_id: str, data: dict[str, Any]) -> bool:
        database = get_firestore_client()
        reference = database.collection(self.collection).document(history_id)
        snapshot = reference.get()
        if not snapshot.exists:
            return False

        existing = snapshot.to_dict() or {}
        if existing.get("userId") != user_id:
            return False

        payload = dict(data)
        payload.pop("userId", None)
        payload.pop("createdAt", None)
        payload["updatedAt"] = firestore.SERVER_TIMESTAMP
        reference.update(payload)
        return True

    @staticmethod
    def _serialise_timestamps(item: dict[str, Any]) -> None:
        for key in ("createdAt", "updatedAt"):
            value = item.get(key)
            if value is not None and hasattr(value, "isoformat"):
                item[key] = value.isoformat()
