"""Firestore client setup for SPOT AI."""

from __future__ import annotations

import os
from pathlib import Path

import firebase_admin
from dotenv import load_dotenv
from firebase_admin import credentials, firestore


def get_firestore_client():
    """Return the initialized Firestore client.

    Set ``FIREBASE_SERVICE_ACCOUNT_PATH`` to a Firebase service-account JSON
    file. When it is absent, Firebase Admin uses Application Default
    Credentials, which is useful on Google Cloud.
    """

    load_dotenv()

    if not firebase_admin._apps:
        service_account_path = os.getenv("FIREBASE_SERVICE_ACCOUNT_PATH")

        if service_account_path:
            credential_file = Path(service_account_path).expanduser()
            if not credential_file.is_file():
                raise FileNotFoundError(
                    "FIREBASE_SERVICE_ACCOUNT_PATH does not point to a file: "
                    f"{credential_file}"
                )
            firebase_admin.initialize_app(
                credentials.Certificate(str(credential_file))
            )
        else:
            firebase_admin.initialize_app()

    return firestore.client()
