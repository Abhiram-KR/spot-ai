from __future__ import annotations

import traceback

from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from app.database.firebase_auth import verify_id_token

bearer_scheme = HTTPBearer(auto_error=False)


def get_current_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
) -> dict:

    if credentials is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Missing Authorization header.",
            headers={"WWW-Authenticate": "Bearer"},
        )

    if credentials.scheme.lower() != "bearer":
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authorization scheme must be Bearer.",
            headers={"WWW-Authenticate": "Bearer"},
        )

    try:
        decoded_token = verify_id_token(credentials.credentials)

        print("Firebase token verified successfully")
        print("Firebase UID:", decoded_token.get("uid"))
        print("Firebase project:", decoded_token.get("aud"))

        return decoded_token

    except Exception as e:
        print("\n===== FIREBASE TOKEN VERIFICATION ERROR =====")
        print(type(e).__name__)
        print(str(e))
        traceback.print_exc()
        print("=============================================\n")

        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=f"Firebase verification failed: {type(e).__name__}: {str(e)}",
            headers={"WWW-Authenticate": "Bearer"},
        )
