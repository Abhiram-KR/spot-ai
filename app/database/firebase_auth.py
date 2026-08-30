"""Firebase Authentication helpers for FastAPI."""

from __future__ import annotations

from firebase_admin import auth

from app.database.firebase import get_firestore_client


def verify_id_token(id_token: str) -> dict:
    """Verify a Firebase ID token and return its decoded claims."""
    # This also initializes the Firebase Admin SDK if it has not already
    # been initialized.
    get_firestore_client()

    return auth.verify_id_token(id_token)
