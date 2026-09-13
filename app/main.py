import os
from fastapi import Depends, FastAPI, HTTPException, Query
from fastapi.responses import FileResponse, HTMLResponse
from pydantic import BaseModel
from app.api.destination import router as destination_router
from app.api.admin_api import router as admin_router
from app.adapters.api_mapper import build_api_response
from app.api.schemas import ApiResponseSchema
from app.api.destination import router as destination_router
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
    version="1.0"
)
app.include_router(destination_router)
app.include_router(admin_router)

ADMIN_HTML_PATH = os.path.join(os.path.dirname(__file__), "static", "admin", "index.html")
ADMIN_LOGO_PATH = os.path.join(os.path.dirname(__file__), "static", "admin", "yatra_logo.png")

@app.get("/admin", response_class=HTMLResponse)
def admin_portal():
    if os.path.exists(ADMIN_HTML_PATH):
        with open(ADMIN_HTML_PATH, "r", encoding="utf-8") as f:
            return f.read()
    return "<h3>Admin Portal HTML file not found.</h3>"


@app.get("/admin/logo")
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
        "message": "SPOT AI Backend Running"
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


@app.post("/spot/chat", response_model=SpotChatResponse)
def spot_chat(request: SpotChatRequest, current_user: dict = Depends(get_current_user)):
    """Process a SPOT message; the client may save it later if selected."""
    user_id = current_user["uid"]
    ConversationContext.set_user(user_id)
    try:
        result = spot.process(request.message)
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
        raise HTTPException(status_code=404, detail="Destination not found")
    return {"success": True, "place": place}


@app.get("/places/{place_name}/enrich")
def enrich_place(place_name: str):
    """Return live enrichment data (weather, distance, etc) for a place."""
    place = place_repository.find(place_name)
    if place is None:
        raise HTTPException(status_code=404, detail="Destination not found")
    
    latitude = None
    longitude = None
    if "location" in place:
        latitude = place["location"].get("latitude")
        longitude = place["location"].get("longitude")
    elif "geoPoint" in place:
        latitude = place["geoPoint"].get("latitude")
        longitude = place["geoPoint"].get("longitude")

    from app.services.location_enrichment_service import LocationEnrichmentService
    service = LocationEnrichmentService()
    info = service.get_live_info(place.get("name", place_name), latitude, longitude)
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
