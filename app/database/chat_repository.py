"""Firestore persistence for SPOT AI conversations."""

from __future__ import annotations

from typing import Any

from firebase_admin import firestore

from app.database.firebase import get_firestore_client


class ChatRepository:
    """Store and retrieve SPOT AI chat messages for individual users."""

    def __init__(self, collection: str = "spot_ai_chats"):
        self.collection = collection

    def save_message(
        self,
        *,
        user_id: str,
        destination: str | None,
        user_message: str,
        spot_response: str,
    ) -> str:
        database = get_firestore_client()
        reference = database.collection(self.collection).document()
        reference.set(
            {
                "userId": user_id,
                "destination": destination,
                "userMessage": user_message,
                "spotResponse": spot_response,
                "createdAt": firestore.SERVER_TIMESTAMP,
            }
        )
        return reference.id

    def list_messages(self, *, user_id: str, limit: int = 50) -> list[dict[str, Any]]:
        database = get_firestore_client()
        query = (
            database.collection(self.collection)
            .where("userId", "==", user_id)
            .order_by("createdAt", direction=firestore.Query.DESCENDING)
            .limit(limit)
        )

        messages: list[dict[str, Any]] = []
        for document in query.stream():
            item = document.to_dict() or {}
            item["chatId"] = document.id
            timestamp = item.get("createdAt")
            if timestamp is not None and hasattr(timestamp, "isoformat"):
                item["createdAt"] = timestamp.isoformat()
            messages.append(item)
        return messages

    def delete_message(self, *, user_id: str, chat_id: str) -> bool:
        database = get_firestore_client()
        reference = database.collection(self.collection).document(chat_id)
        doc = reference.get()
        if not doc.exists or doc.to_dict().get("userId") != user_id:
            return False
        reference.delete()
        return True
