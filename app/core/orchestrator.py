from app.services.intent_engine import detect_intent
from app.workflows.search_workflow import SearchWorkflow
from app.services.conversation_engine import ConversationEngine
from app.models.travel_response import TravelResponse
from app.services.response_generator import ResponseGenerator, clean_response_text
from app.services.conversation_context import ConversationContext
from app.connectors.geocoding_client import GeocodingClient


class OnlineOrchestrator:
    """
    SPOT Online AI orchestrator.

    Handles all intents that require live network access:
      - Live weather (OpenWeather API)
      - Place search (Geoapify)
      - Place information (Wikipedia + Pixabay)
      - Live travel updates and holiday checks (Gemini + Google Search grounding)
      - AI trip planning and budget estimation (Gemini)
      - Trip saving (Gemini + Firestore)

    This class must NOT be used when the device is offline.
    Use OfflineOrchestrator for network-free operation.
    """

    def __init__(self):
        self.search = SearchWorkflow()
        self.chat = ConversationEngine()
        self.response_gen = ResponseGenerator()
        self.geocoder = GeocodingClient()
        self.context = ConversationContext()

    def process(self, user_query: str, user_location: dict | None = None):
        # Augment query if user provides verified secure current location
        effective_query = user_query
        if user_location:
            loc_name = user_location.get("locality") or ""
            lat = user_location.get("latitude")
            lng = user_location.get("longitude")
            lower_q = user_query.lower()
            if any(k in lower_q for k in ["near me", "around me", "from here", "here", "nearby", "closest", "how far", "current location"]):
                coords_str = f"({lat:.4f}, {lng:.4f})" if lat is not None and lng is not None else ""
                loc_desc = f"{loc_name} {coords_str}".strip()
                effective_query = f"{user_query} [User verified live location: {loc_desc}]"

        # First handle simple conversational intents (greeting, thanks, bye, help)
        conversation = self.chat.detect(user_query)

        if conversation == "greeting":
            # Keep greetings fast and predictable; a language-model response
            # here can otherwise become an unnecessarily long paragraph.
            answer = (
                "Hey! I’m SPOT, your travel companion. Tell me where you’d "
                "like to go, and I’ll help plan the perfect itinerary. 🌍"
            )
            self.context.add_to_history(user_query, answer)
            return TravelResponse(
                title="",
                summary="",
                places=[],
                answer=answer
            )

        elif conversation == "identity":
            answer = "I'm SPOT, your travel guide. I can help with places, routes, weather, safety updates, and trip plans."
            self.context.add_to_history(user_query, answer)
            return TravelResponse(title="", summary="", places=[], answer=answer)

        elif conversation == "wellbeing":
            answer = "I'm doing great — thanks for asking! Where would you like to explore next?"
            self.context.add_to_history(user_query, answer)
            return TravelResponse(title="", summary="", places=[], answer=answer)

        elif conversation == "compliment":
            answer = "That's very nice of you — thank you! I'm glad I could help."
            self.context.add_to_history(user_query, answer)
            return TravelResponse(title="", summary="", places=[], answer=answer)

        elif conversation == "thanks":
            answer = "Sure, no problem — I'm happy to help!"
            self.context.add_to_history(user_query, answer)
            return TravelResponse(
                title="",
                summary="",
                places=[],
                answer=answer
            )

        elif conversation == "bye":
            answer = clean_response_text(
                self.response_gen.generate_conversational_response(effective_query)
            )
            self.context.add_to_history(user_query, answer)
            return TravelResponse(
                title="",
                summary="",
                places=[],
                answer=answer
            )

        elif conversation == "help":
            answer = clean_response_text(
                self.response_gen.generate_conversational_response(effective_query)
            )
            self.context.add_to_history(user_query, answer)
            return TravelResponse(
                title="",
                summary="",
                places=[],
                answer=answer
            )

        # Fallback to intent detection for travel-related queries
        intent = detect_intent(effective_query)

        # If intent has no location but user provided live location, use it as fallback
        if not intent.get("location") and user_location and user_location.get("locality"):
            intent["location"] = user_location["locality"]

        if intent["intent"] == "search_places":
            # Validate that we have location and category
            if not intent.get("location") or not intent.get("category"):
                answer = clean_response_text(
                    self.response_gen.generate_conversational_response(effective_query)
                )
                self.context.add_to_history(user_query, answer)
                return TravelResponse(
                    title="",
                    summary="",
                    places=[],
                    answer=answer
                )

            # Update context with location and category
            self.context.update_location(intent["location"])
            self.context.update_category(intent["category"])

            result = self.search.execute(
                location=intent["location"],
                category=intent["category"],
                user_query=user_query
            )
            
            self.context.add_to_history(
                user_query, 
                result.answer or result.summary,
                location=intent["location"],
                category=intent["category"]
            )
            
            return result

        # Weather check - fetch and describe weather for location (ULTRA-CONCISE)
        elif intent["intent"] == "weather_check":
            location = intent.get("location", "")
            if location:
                self.context.update_location(location)
                try:
                    coords = self.geocoder.get_coordinates(location)
                    if coords:
                        # Preserve Markdown bolding for important weather warnings.
                        answer = self.response_gen.generate_weather_focused_response(
                            location,
                            coords["latitude"],
                            coords["longitude"]
                        )
                        self.context.add_to_history(user_query, answer, location=location)
                        return TravelResponse(
                            title=f"Weather in {location}",
                            summary="",
                            places=[],
                            answer=answer
                        )
                except Exception:
                    pass
            
            answer = (
                f"🌐 Live weather is unavailable for {location}. Try again shortly."
                if location
                else "Which destination would you like the weather for?"
            )
            self.context.add_to_history(user_query, answer)
            return TravelResponse(
                title="",
                summary="",
                places=[],
                answer=answer
            )

        # Live incidents, disaster impacts, closures, and other current travel updates.
        elif intent["intent"] == "live_travel_update":
            location = intent.get("location", "")
            if location:
                self.context.update_location(location)
            answer = clean_response_text(
                self.response_gen.generate_live_travel_update(user_query, location)
            )
            self.context.add_to_history(user_query, answer, location=location or None)
            return TravelResponse(
                title=f"Live update: {location}" if location else "Live travel update",
                summary="",
                places=[],
                answer=answer,
            )

        # A holiday answer needs a jurisdiction; the response generator asks
        # for one when it cannot use a location from the current conversation.
        elif intent["intent"] == "holiday_check":
            location = intent.get("location", "")
            if location:
                self.context.update_location(location)
            answer = clean_response_text(
                self.response_gen.generate_holiday_update(user_query, location)
            )
            self.context.add_to_history(user_query, answer, location=location or None)
            return TravelResponse(
                title=f"Holiday check: {location}" if location else "Holiday check",
                summary="",
                places=[],
                answer=answer,
            )

        # Safety advice
        elif intent["intent"] == "safety_advice":
            location = intent.get("location", "")
            if location:
                self.context.update_location(location)
                answer = clean_response_text(
                    self.response_gen.generate_safety_response(location)
                )
                self.context.add_to_history(user_query, answer, location=location)
                return TravelResponse(
                    title=f"Safety Tips for {location}",
                    summary="",
                    places=[],
                    answer=answer
                )

        # For trip planning, budget estimation
        elif intent["intent"] in ["plan_trip", "budget_estimation"]:
            location = intent.get("location", "")
            if location:
                self.context.update_location(location)

            answer = clean_response_text(
                self.response_gen.generate_conversational_response(user_query)
            )
            self.context.add_to_history(user_query, answer, location=location)

            calendar_data = None
            if intent.get("date"):
                date_value = intent["date"]
                if " to " in date_value:
                    start_date, end_date = date_value.split(" to ", 1)
                else:
                    start_date = end_date = date_value
                calendar_data = {
                    "start_date": start_date,
                    "end_date": end_date,
                    "editable": True,
                    "highlighted_dates": [start_date, end_date]
                }

            budget_data = None
            if intent.get("budget"):
                budget_data = {
                    "amount": intent["budget"],
                    "currency": "INR",
                    "editable": True,
                    "animation": "incremental"
                }

            return TravelResponse(
                title=intent["intent"].replace("_", " ").title(),
                summary=answer,
                places=[],
                answer=answer,
                calendar=calendar_data,
                budget=budget_data
            )

        # Save trip plan automatically to Travel History
        elif intent["intent"] == "save_trip":
            user_id = self.context.get_user()
            location = intent.get("location") or self.context.get_last_location() or "Unknown Destination"
            
            from app.ai.gemini_service import ask_spot
            note_content = ask_spot(
                f"Based on the following conversation, generate a short but detailed trip itinerary/notes for {location}. Keep it concise and format it nicely in Markdown.\n\nConversation:\n{self.context.get_context_summary()}"
            )

            from app.database.travel_history_repository import TravelHistoryRepository
            history_repo = TravelHistoryRepository()
            history_repo.create(
                user_id=user_id,
                data={
                    "destination": location,
                    "noteTitle": f"Trip Plan: {location}",
                    "noteContent": note_content,
                    "checklist": ["Tickets", "ID Cards", "Camera", "Chargers"]
                }
            )

            answer = f"✅ I've saved a detailed trip plan for **{location}** directly to your **Travel History** based on our conversation! You can view the full details there anytime."
            self.context.add_to_history(user_query, answer, location=location)
            return TravelResponse(
                title=f"Trip Saved: {location}",
                summary="",
                places=[],
                answer=answer
            )

        # Place information queries (Wikipedia + highlights)
        elif intent["intent"] == "place_info":
            place_name = intent.get("location", "")
            if place_name:
                self.context.update_location(place_name)
                
                from app.services.place_info_service import PlaceInfoService
                place_service = PlaceInfoService()
                
                # Get comprehensive place info
                place_info = place_service.get_place_info(place_name)
                from app.services.location_enrichment_service import LocationEnrichmentService
                live_info = LocationEnrichmentService().get_live_info(
                    place_info.get("name", place_name),
                    place_info.get("latitude"),
                    place_info.get("longitude"),
                )
                
                # Format response
                response_text = place_service.format_place_info_response(place_info)
                
                self.context.add_to_history(user_query, response_text, location=place_name)
                
                image_carousel = place_info.get("images", [])
                if not image_carousel and place_info.get("image"):
                    image_carousel.append(place_info.get("image"))

                return TravelResponse(
                    title=place_info.get("name", place_name),
                    summary=response_text,
                    places=[],
                    answer=response_text,
                    image=image_carousel[0] if image_carousel else None,
                    highlights=place_info.get("highlights", []),
                    best_time=place_info.get("best_time", ""),
                    image_carousel=image_carousel,
                    map_data={
                        "latitude": place_info.get("latitude"),
                        "longitude": place_info.get("longitude"),
                        "label": place_info.get("name", place_name),
                        "redirect_url": f"https://www.google.com/maps/search/{place_name.replace(' ', '+')}"
                    },
                    live_info=live_info,
                    predefined_info=place_info.get("predefined_info"),
                )

        # Catch-all: use AI to respond to unsupported intents
        else:
            answer = clean_response_text(
                self.response_gen.generate_conversational_response(user_query)
            )
            self.context.add_to_history(user_query, answer)
            return TravelResponse(
                title="",
                summary="",
                places=[],
                answer=answer
            )


# ---------------------------------------------------------------------------
# Backward-compatible alias
# main.py and existing tests import SpotCore; keep this alias so nothing breaks.
# ---------------------------------------------------------------------------
SpotCore = OnlineOrchestrator
