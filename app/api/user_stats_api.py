"""
User Statistics & Feedback API for Yatra Admin Portal.
Tracks registered APK users and collects text+rating feedback.
"""
from __future__ import annotations

import time
from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel

try:
    import firebase_admin
    from firebase_admin import credentials, firestore as fs
    def _get_firestore():
        try:
            if not firebase_admin._apps:
                import os
                sa_path = os.environ.get("FIREBASE_SERVICE_ACCOUNT_PATH", "./firebase-service-account.json")
                cred = credentials.Certificate(sa_path)
                firebase_admin.initialize_app(cred)
            return fs.client()
        except Exception as e:
            print(f"Firestore init error: {e}")
            return None
    FIRESTORE_AVAILABLE = True
except ImportError:
    FIRESTORE_AVAILABLE = False
    def _get_firestore():
        return None

router = APIRouter(tags=["User Stats"])

# -------------------------------------------------------
# Request Models
# -------------------------------------------------------

class DeviceRegistrationRequest(BaseModel):
    uid: str
    email: Optional[str] = None
    display_name: Optional[str] = None
    app_version: Optional[str] = None
    device_model: Optional[str] = None
    os_version: Optional[str] = None

class FeedbackRequest(BaseModel):
    uid: Optional[str] = None
    message: str
    rating: int  # 1-5
    app_version: Optional[str] = None
    destination_context: Optional[str] = None  # e.g. destination name if feedback is about a place

# -------------------------------------------------------
# User Registration (called silently from APK on login)
# -------------------------------------------------------

@router.post("/api/user/register-device")
def register_device(req: DeviceRegistrationRequest):
    """Silently registers the APK user in Firestore users collection. Called on every app launch."""
    if not FIRESTORE_AVAILABLE:
        return {"success": False, "message": "Firestore not available"}
    db = _get_firestore()
    if db is None:
        return {"success": False, "message": "Could not connect to Firestore"}
    try:
        user_ref = db.collection("users").document(req.uid)
        user_doc = user_ref.get()
        now = int(time.time() * 1000)
        if user_doc.exists:
            # Update last seen
            user_ref.update({
                "last_seen": now,
                "app_version": req.app_version or "",
                "device_model": req.device_model or "",
            })
        else:
            # First time registration
            user_ref.set({
                "uid": req.uid,
                "email": req.email or "",
                "display_name": req.display_name or "",
                "app_version": req.app_version or "",
                "device_model": req.device_model or "",
                "os_version": req.os_version or "",
                "first_seen": now,
                "last_seen": now,
            })
        return {"success": True}
    except Exception as e:
        return {"success": False, "message": str(e)}

# -------------------------------------------------------
# Feedback Submission (from APK)
# -------------------------------------------------------

@router.post("/api/user/feedback")
def submit_feedback(req: FeedbackRequest):
    """Submit user feedback with text + rating 1-5."""
    if not req.message or not req.message.strip():
        raise HTTPException(status_code=400, detail="Feedback message is required.")
    if req.rating < 1 or req.rating > 5:
        raise HTTPException(status_code=400, detail="Rating must be between 1 and 5.")
    if not FIRESTORE_AVAILABLE:
        return {"success": False, "message": "Firestore not available"}
    db = _get_firestore()
    if db is None:
        return {"success": False, "message": "Could not connect to Firestore"}
    try:
        now = int(time.time() * 1000)
        db.collection("feedback").add({
            "uid": req.uid or "anonymous",
            "message": req.message.strip(),
            "rating": req.rating,
            "app_version": req.app_version or "",
            "destination_context": req.destination_context or "",
            "timestamp": now,
        })
        return {"success": True, "message": "Thank you for your feedback!"}
    except Exception as e:
        return {"success": False, "message": str(e)}

# -------------------------------------------------------
# Admin Stats Endpoint
# -------------------------------------------------------

@router.get("/api/admin/user-stats")
def get_user_stats():
    """Returns total user count and feedback list for the admin dashboard."""
    if not FIRESTORE_AVAILABLE:
        return {"success": False, "total_users": 0, "feedback": [], "message": "Firestore not available"}
    db = _get_firestore()
    if db is None:
        return {"success": False, "total_users": 0, "feedback": [], "message": "Could not connect to Firestore"}
    try:
        # Count users
        users_ref = db.collection("users").stream()
        users = [{"uid": u.id, **u.to_dict()} for u in users_ref]
        total_users = len(users)

        # Get feedback (last 50, newest first)
        feedback_ref = db.collection("feedback").order_by(
            "timestamp", direction=fs.Query.DESCENDING if hasattr(fs, 'Query') else "DESCENDING"
        ).limit(50).stream()
        feedback_list = []
        for fb in feedback_ref:
            fb_data = fb.to_dict()
            fb_data["id"] = fb.id
            feedback_list.append(fb_data)

        # Average rating
        avg_rating = 0.0
        if feedback_list:
            ratings = [f.get("rating", 0) for f in feedback_list if f.get("rating")]
            avg_rating = round(sum(ratings) / len(ratings), 1) if ratings else 0.0

        return {
            "success": True,
            "total_users": total_users,
            "avg_rating": avg_rating,
            "total_feedback": len(feedback_list),
            "feedback": feedback_list,
            "recent_users": sorted(users, key=lambda x: x.get("last_seen", 0), reverse=True)[:10]
        }
    except Exception as e:
        return {"success": False, "total_users": 0, "feedback": [], "message": str(e)}
