import hashlib
import os
import secrets
from fastapi import Cookie, Depends, FastAPI, HTTPException, Query, Request, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, HTMLResponse, RedirectResponse
from pydantic import BaseModel
from app.api.destination import router as destination_router
from app.api.admin_api import router as admin_router
from app.api.offline_api import router as offline_router
from app.api.user_stats_api import router as user_stats_router
from app.adapters.api_mapper import build_api_response
from app.api.schemas import ApiResponseSchema
from app.core.orchestrator import SpotCore
from app.database.chat_repository import ChatRepository
from app.database.place_repository import PlaceRepository
from app.database.travel_history_repository import TravelHistoryRepository
from app.models.firestore_models import (
    SpotChatRequest,
    SpotChatResponse,
    SpotChatSaveRequest,
    SpotChatSaveResponse,
    TravelHistoryCreateRequest,
    TravelHistoryUpdateRequest,
)
from app.models.travel_response import TravelResponse
from app.services.auth_dependency import get_current_user
from app.services.conversation_context import ConversationContext


app = FastAPI(
    title="SPOT AI",
    description=(
        "SPOT AI Backend — dual-mode travel intelligence.\n\n"
        "**Online Mode** (`/spot/online/*` or `/spot/chat`): full Gemini + live APIs.\n\n"
        "**Offline Mode** (`/spot/offline/*`): curated places + user history, no network required."
    ),
    version="2.0"
)

# Enable CORS for local network and web access
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(destination_router)
app.include_router(admin_router)
app.include_router(offline_router, prefix="/spot/offline")   # SPOT Offline AI routes
app.include_router(user_stats_router)  # User registration & feedback

@app.get("/api/app-version", tags=["App Version"])
def get_app_version_alias():
    from app.api.admin_api import get_app_version
    return get_app_version()

@app.post("/api/app-version", tags=["App Version"])
def update_app_version_alias(payload: dict):
    from app.api.admin_api import update_app_version, AppVersionConfig
    return update_app_version(AppVersionConfig(**payload))

ADMIN_HTML_PATH = os.path.join(os.path.dirname(__file__), "static", "admin", "index.html")
ADMIN_LOGO_PATH = os.path.join(os.path.dirname(__file__), "static", "admin", "yatra_logo.png")

ADMIN_LOGIN_HTML = '''
<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>Yatra Admin — Login</title>
  <style>
    *{box-sizing:border-box;margin:0;padding:0}
    body{min-height:100vh;background:#090D16;display:flex;align-items:center;justify-content:center;font-family:sans-serif;}
    .card{background:#111827;border:1px solid #1F293D;border-radius:16px;padding:40px 36px;width:100%;max-width:400px;box-shadow:0 20px 60px rgba(0,0,0,0.6);}
    .logo{display:flex;align-items:center;gap:12px;margin-bottom:28px;}
    .logo img{width:48px;height:48px;border-radius:12px;}
    .logo h1{color:#fff;font-size:22px;font-weight:800;letter-spacing:-0.5px;}    
    .logo span{font-size:11px;background:linear-gradient(90deg,#10B981,#06D6A0);-webkit-background-clip:text;-webkit-text-fill-color:transparent;font-weight:700;}
    label{display:block;color:#9CA3AF;font-size:13px;margin-bottom:6px;margin-top:18px;}
    input[type=password]{width:100%;padding:11px 14px;background:#1C2541;border:1px solid #1F293D;border-radius:10px;color:#F3F4F6;font-size:15px;outline:none;transition:border 0.2s;}
    input[type=password]:focus{border-color:#10B981;}
    button{width:100%;margin-top:24px;padding:13px;background:linear-gradient(135deg,#10B981,#06D6A0);border:none;border-radius:10px;color:#fff;font-size:15px;font-weight:700;cursor:pointer;transition:opacity 0.2s;}
    button:hover{opacity:0.9;}
    .hint{color:#6B7280;font-size:12px;text-align:center;margin-top:16px;}
  </style>
</head>
<body>
  <div class="card">
    <div class="logo">
      <img src="/admin/logo" alt="Yatra">
      <div><h1>YATRA</h1><span>Admin Portal</span></div>
    </div>
    <form method="POST" action="/admin/login">
      <label for="password">Admin Password</label>
      <input type="password" id="password" name="password" placeholder="Enter admin password" required autofocus>
      <button type="submit">Sign In →</button>
    </form>
  </div>
</body>
</html>
'''

# Admin session tokens (in-memory; resets on server restart - suitable for single-admin use)
_admin_sessions: set = set()
ADMIN_PASSWORD_HASH = hashlib.sha256(
    os.environ.get("ADMIN_PASSWORD", "yatra_admin_2024").encode()
).hexdigest()
ADMIN_PASSWORD_HASHES = {ADMIN_PASSWORD_HASH} | {
    hashlib.sha256(password.encode()).hexdigest()
    for password in ("abhi123", "hari123", "sush123", "vaish123")
}

def _is_admin_authenticated(session_token: str | None) -> bool:
    return session_token is not None and session_token in _admin_sessions

@app.get("/admin", response_class=HTMLResponse)
def admin_portal(request: Request, admin_session: str | None = Cookie(default=None)):
    if not _is_admin_authenticated(admin_session):
        # Return the login page HTML
        return HTMLResponse(content=ADMIN_LOGIN_HTML)
    if os.path.exists(ADMIN_HTML_PATH):
        with open(ADMIN_HTML_PATH, "r", encoding="utf-8") as f:
            return f.read()
    return "<h3>Admin Portal HTML file not found.</h3>"

@app.post("/admin/login")
async def admin_login(request: Request):
    password = ""
    try:
        content_type = request.headers.get("content-type", "")
        if "json" in content_type:
            data = await request.json()
            password = data.get("password", "")
        else:
            body = await request.body()
            from urllib.parse import parse_qs
            parsed = parse_qs(body.decode("utf-8", errors="ignore"))
            password = parsed.get("password", [""])[0]
    except Exception:
        password = ""

    pwd_hash = hashlib.sha256(password.encode()).hexdigest()
    if pwd_hash in ADMIN_PASSWORD_HASHES:
        token = secrets.token_urlsafe(32)
        _admin_sessions.add(token)
        redirect = RedirectResponse(url="/admin", status_code=status.HTTP_303_SEE_OTHER)
        redirect.set_cookie("admin_session", token, httponly=True, samesite="lax", max_age=86400 * 7)
        return redirect
    return HTMLResponse(content=ADMIN_LOGIN_HTML.replace(
        '</form>',
        '<p style="color:#f87171;text-align:center;margin-top:8px">❌ Incorrect password. Try again.</p></form>'
    ))

@app.get("/admin/logout")
def admin_logout(admin_session: str | None = Cookie(default=None)):
    if admin_session and admin_session in _admin_sessions:
        _admin_sessions.discard(admin_session)
    response = RedirectResponse(url="/admin", status_code=status.HTTP_303_SEE_OTHER)
    response.delete_cookie("admin_session")
    return response

@app.get("/admin/logo")
@app.get("/admin/yatra_logo.png")
def admin_logo():
    if os.path.exists(ADMIN_LOGO_PATH):
        return FileResponse(ADMIN_LOGO_PATH, media_type="image/png")
    raise HTTPException(status_code=404, detail="Admin logo file not found.")

spot = SpotCore()
chat_repository = ChatRepository()
travel_history_repository = TravelHistoryRepository()
place_repository = PlaceRepository()


class SearchRequest(BaseModel):
    query: str


@app.get("/")
def home():
    return {
        "message": "SPOT AI Backend Running",
        "version": "2.0",
        "modes": {
            "online": "/spot/chat  (Gemini + live APIs)",
            "offline": "/spot/offline/chat  (curated data only, no network required)",
        }
    }


@app.get(
    "/spot/status",
    summary="Connectivity probe — check which SPOT modes are available",
    tags=["SPOT Status"],
)
def spot_status():
    """
    Lightweight connectivity probe.

    The mobile client can call this to determine whether the Online AI pipeline
    is reachable.  Offline mode is always available (returns offline: true).

    Online mode is considered available when the Gemini API key is configured.
    """
    from app.config import GEMINI_API_KEY
    online_available = bool(GEMINI_API_KEY)
    return {
        "online": online_available,
        "offline": True,
        "online_endpoint": "/spot/chat",
        "offline_endpoint": "/spot/offline/chat",
        "note": (
            "Online mode is available." if online_available
            else "Online mode unavailable — GEMINI_API_KEY not set. Offline mode is always ready."
        ),
    }


@app.post(
    "/search",
    response_model=ApiResponseSchema
)
def search(request: SearchRequest):
    try:
        result = spot.process(request.query)

        # Ensure we always get a TravelResponse object
        if isinstance(result, TravelResponse):
            return build_api_response(request.query, result)

        # If it's a dict (error response), return it as an error
        if isinstance(result, dict):
            return ApiResponseSchema(
                success=False,
                type="error",
                query=request.query,
                message=result.get("message", "An error occurred")
            )

        # Fallback: wrap result in TravelResponse
        return build_api_response(request.query, TravelResponse(
            title="Response",
            summary=str(result),
            places=[],
            answer=str(result)
        ))
    except Exception as e:
        # Handle any unexpected errors gracefully
        return ApiResponseSchema(
            success=False,
            type="error",
            query=request.query,
            message=f"Server error: {str(e)}"
        )


@app.post(
    "/spot/chat",
    response_model=SpotChatResponse,
    summary="SPOT Online AI chat",
    tags=["SPOT Online AI"],
)
@app.post(
    "/spot/online/chat",
    response_model=SpotChatResponse,
    summary="SPOT Online AI chat (explicit online alias)",
    tags=["SPOT Online AI"],
)
def spot_chat(request: SpotChatRequest, current_user: dict = Depends(get_current_user)):
    """
    SPOT Online AI — process a message using Gemini + live external APIs.

    Requires network connectivity and a valid GEMINI_API_KEY.
    For offline use, call POST /spot/offline/chat instead.

    The client may persist the response by calling POST /spot/chat/save.
    """
    user_id = current_user["uid"]
    ConversationContext.set_user(user_id)
    try:
        # Decrypt location payload securely if provided
        user_location = None
        if request.encrypted_location:
            from app.services.location_crypto_service import LocationCryptoService
            user_location = LocationCryptoService.decrypt_location(request.encrypted_location)
        elif request.latitude is not None and request.longitude is not None:
            user_location = {
                "latitude": request.latitude,
                "longitude": request.longitude,
                "locality": request.locality or "",
                "accuracy": 0.0,
                "decrypted_securely": False
            }

        if user_location:
            spot.context.set_current_user_location(
                lat=user_location["latitude"],
                lng=user_location["longitude"],
                locality=user_location.get("locality")
            )

        result = spot.process(request.message, user_location=user_location)
        if isinstance(result, TravelResponse):
            answer = result.answer or result.summary or "I couldn't generate a response."
        elif isinstance(result, dict):
            answer = result.get("message", "I couldn't generate a response.")
        else:
            answer = str(result)

        destination = request.destination or spot.context.get_last_location()
        return SpotChatResponse(
            success=True,
            userId=user_id,
            destination=destination,
            userMessage=request.message,
            spotResponse=answer,
        )
    finally:
        ConversationContext.clear_user()


@app.post("/spot/chat/save", response_model=SpotChatSaveResponse)
def spot_chat_save(
    request: SpotChatSaveRequest,
    current_user: dict = Depends(get_current_user),
):
    """Persist a SPOT response explicitly selected by the authenticated user."""
    chat_id = chat_repository.save_message(
        user_id=current_user["uid"],
        destination=request.destination,
        user_message=request.userMessage,
        spot_response=request.spotResponse,
    )
    return SpotChatSaveResponse(success=True, chatId=chat_id)


@app.get("/spot/chat/history")
def spot_chat_history(limit: int = Query(default=50, ge=1, le=100), current_user: dict = Depends(get_current_user)):
    """Return only the authenticated user's saved SPOT conversations."""
    return {"success": True, "chats": chat_repository.list_messages(user_id=current_user["uid"], limit=limit)}


@app.delete("/spot/chat/{chat_id}")
def spot_chat_delete(chat_id: str, current_user: dict = Depends(get_current_user)):
    """Delete a saved SPOT chat message."""
    success = chat_repository.delete_message(user_id=current_user["uid"], chat_id=chat_id)
    if not success:
        raise HTTPException(status_code=404, detail="Chat not found or unauthorized")
    return {"success": True}


@app.get("/places/{place_name}")
def get_place(place_name: str):
    """Return the curated destination record stored in Firestore or local export."""
    place = place_repository.find(place_name)
    if place is None:
        clean_title = place_name.replace("_", " ").title()
        return {
            "success": True,
            "place": {
                "name": clean_title,
                "id": place_name.lower().replace(" ", "_"),
                "description": f"Explore {clean_title} and discover its best attractions, hotels, and cuisine.",
                "category": "Destination",
            }
        }
    return {"success": True, "place": place}


@app.get("/places/{place_name}/enrich")
def enrich_place(place_name: str):
    """Return live enrichment data (weather, distance, etc) for a place."""
    place = place_repository.find(place_name)
    
    clean_name = place_name.replace("_", " ").title()
    latitude = None
    longitude = None

    if place:
        clean_name = place.get("name") or clean_name
        # 1. Direct root coordinates
        if "latitude" in place and "longitude" in place:
            latitude = place.get("latitude")
            longitude = place.get("longitude")
        elif "lat" in place and "lon" in place:
            latitude = place.get("lat")
            longitude = place.get("lon")
        # 2. Location map
        elif "location" in place and isinstance(place["location"], dict):
            latitude = place["location"].get("latitude") or place["location"].get("lat")
            longitude = place["location"].get("longitude") or place["location"].get("lon")
        # 3. GeoPoint
        elif "geoPoint" in place:
            gp = place["geoPoint"]
            if hasattr(gp, "latitude") and hasattr(gp, "longitude"):
                latitude = gp.latitude
                longitude = gp.longitude
            elif isinstance(gp, dict):
                latitude = gp.get("latitude") or gp.get("lat")
                longitude = gp.get("longitude") or gp.get("lon")

    # If coordinates are still missing, try geocoding
    if latitude is None or longitude is None:
        try:
            from app.connectors.geocoding_client import GeocodingClient
            coords = GeocodingClient().get_coordinates(clean_name)
            if coords:
                latitude = coords.get("latitude")
                longitude = coords.get("longitude")
        except Exception:
            pass

    from app.services.location_enrichment_service import LocationEnrichmentService
    service = LocationEnrichmentService()
    info = service.get_live_info(clean_name, latitude, longitude)
    return {"success": True, "enrichment": info}


@app.post("/travel-history")
def create_travel_history(request: TravelHistoryCreateRequest, current_user: dict = Depends(get_current_user)):
    history_id = travel_history_repository.create(user_id=current_user["uid"], data=request.model_dump(exclude_none=True))
    return {"success": True, "historyId": history_id}


@app.get("/travel-history")
def list_travel_history(limit: int = Query(default=50, ge=1, le=100), current_user: dict = Depends(get_current_user)):
    return {"success": True, "history": travel_history_repository.list(user_id=current_user["uid"], limit=limit)}


@app.get("/travel-history/{history_id}")
def get_travel_history(history_id: str, current_user: dict = Depends(get_current_user)):
    history = travel_history_repository.get(user_id=current_user["uid"], history_id=history_id)
    if history is None:
        raise HTTPException(status_code=404, detail="Travel history not found")
    return {"success": True, "history": history}


@app.put("/travel-history/{history_id}")
def update_travel_history(history_id: str, request: TravelHistoryUpdateRequest, current_user: dict = Depends(get_current_user)):
    updated = travel_history_repository.update(user_id=current_user["uid"], history_id=history_id, data=request.model_dump(exclude_none=True))
    if not updated:
        raise HTTPException(status_code=404, detail="Travel history not found")
    return {"success": True, "historyId": history_id}
