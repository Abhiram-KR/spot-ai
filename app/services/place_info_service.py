"""
Place Information Service - Fetches Wikipedia data, images, and highlights
"""

import re

from app.connectors.wikipedia_client import WikipediaClient
from app.connectors.pixabay_client import PixabayClient
from app.ai.gemini_service import ask_spot
from app.services.conversation_context import ConversationContext
from app.database.place_repository import PlaceRepository
from app.services.response_generator import clean_response_text


_AI_ERROR_RESPONSES = (
    "i couldn't process that request",
    "sorry, i'm having trouble connecting",
)


def _is_ai_error_response(value: str | None) -> bool:
    """Return True when the shared AI client returned one of its error messages."""
    if not isinstance(value, str):
        return True
    return any(message in value.strip().lower() for message in _AI_ERROR_RESPONSES)


class PlaceInfoService:
    """Service to fetch and present place information from Wikipedia"""
    
    def __init__(self):
        self.wiki_client = WikipediaClient()
        self.image_client = PixabayClient()
        self.context = ConversationContext()
        self.place_repository = PlaceRepository()
    
    def get_place_info(self, place_name: str) -> dict:
        """
        Fetch comprehensive place information with image and highlights
        
        Returns:
        {
            "name": "Munnar",
            "image": "https://...", // Main image
            "images": ["https://...", "https://..."], // List of images
            "description": "...",
            "summary": "Short summary text",
            "highlights": ["Point 1", "Point 2", "Point 3"],
            "best_time": "Best time to visit",
            "what_to_do": ["Activity 1", "Activity 2"],
            "latitude": 10.0889,
            "longitude": 77.0595
        }
        """
        
        curated_place = self.place_repository.find(place_name)
        try:
            # Fetch from Wikipedia
            wiki_data = self.wiki_client.get_summary(place_name)
            
            if not wiki_data:
                return self._get_fallback_place_info(place_name, curated_place)
            
            # Extract highlights from summary
            highlights = self._extract_highlights(wiki_data.summary, place_name)
            
            # Get additional info using AI
            best_time = self._get_best_time_to_visit(place_name, wiki_data.summary)
            activities = self._get_activities(place_name, wiki_data.summary)
            images = self.image_client.search_images(place_name)
            
            place_info = {
                "name": wiki_data.title or place_name,
                "image": images[0] if images else None,
                "images": images,
                "description": wiki_data.description or "",
                "summary": self._truncate_summary(wiki_data.summary),
                "highlights": highlights,
                "best_time": best_time,
                "what_to_do": activities,
                "latitude": wiki_data.latitude,
                "longitude": wiki_data.longitude,
                "wikipedia_url": wiki_data.article_url,
            }
            return self._merge_curated_place(place_info, curated_place)
        
        except Exception as e:
            return self._get_fallback_place_info(place_name, curated_place)
    
    def format_place_info_response(self, place_info: dict) -> str:
        """Format a short, Markdown-friendly place overview for chat."""
        
        if not place_info or "name" not in place_info:
            return "Sorry, I couldn't find information about that place."
        
        name = place_info.get("name", "")
        description = place_info.get("description", "")
        summary = place_info.get("summary", "")
        highlights = place_info.get("highlights", [])
        best_time = place_info.get("best_time", "")
        
        lines = [f"📍 **{name}**"]

        # Keep the basic context short enough for a chat bubble.
        if summary:
            lines.append(f"**About:** {summary}")

        # The concise Wikipedia description is usually the clearest single
        # attraction. Use a verified highlight if that is not available.
        key_attraction = description or (highlights[0] if highlights else "")
        if key_attraction:
            lines.append(f"**Key attraction:** **{key_attraction}**")

        if best_time:
            lines.append(f"**Best time:** {best_time}")

        wikipedia_url = place_info.get("wikipedia_url")
        if wikipedia_url:
            lines.append(f"[Read more on Wikipedia ↗]({wikipedia_url})")

        return clean_response_text("\n".join(lines))

    
    def _extract_highlights(self, summary: str, place_name: str) -> list:
        """Extract key highlights from Wikipedia summary"""
        
        try:
            prompt = f"""
Extract 3 concise traveler-focused facts from this Wikipedia text about {place_name}:

Text: {summary[:500]}

Return as a simple list (one per line, no bullets):
- Each line must be 12 words or fewer.
- Cover why it is popular, its special feature or history, and a visitor highlight.
- Use only facts supported by the text. Do not invent festivals, events, prices, facilities, or current information.
"""
            
            response = ask_spot(prompt, fallback_response="")
            if _is_ai_error_response(response):
                return self._extract_fallback_highlights(summary)
            
            # Split by newline and clean
            highlights = [
                clean_response_text(h.strip())
                for h in response.split('\n')
                if h.strip() and len(h.strip()) > 5
            ]
            return highlights[:4]  # Return top 4
        
        except Exception:
            # Fallback highlights from text
            return self._extract_fallback_highlights(summary)
    
    def _extract_fallback_highlights(self, summary: str) -> list:
        """Extract highlights if AI fails"""
        
        highlights = []
        
        # Simple keyword extraction
        keywords = [
            ('located', 'Location'),
            ('capital', 'Capital city'),
            ('famous', 'Famous for'),
            ('altitude', 'High altitude'),
            ('waterfall', 'Has waterfalls'),
            ('temple', 'Has temples'),
            ('mountain', 'Mountain region'),
            ('tea', 'Tea plantations'),
            ('historical', 'Historical significance'),
        ]
        
        text_lower = summary.lower()
        for keyword, description in keywords:
            if keyword in text_lower:
                highlights.append(description)
        
        return highlights[:4]
    
    def _get_best_time_to_visit(self, place_name: str, summary: str) -> str:
        """Get best time to visit using AI"""
        
        try:
            prompt = f"""
Based on {place_name} and this info:
{summary[:300]}

What's the best time to visit {place_name}? 
Answer in 1 sentence max. Include season/months.
"""
            
            response = ask_spot(prompt, fallback_response="")
            return clean_response_text(response) if not _is_ai_error_response(response) else "Check local weather and seasons"
        
        except Exception:
            return "Year-round destination"
    
    def _get_activities(self, place_name: str, summary: str) -> list:
        """Get suggested activities using AI"""
        
        try:
            prompt = f"""
For {place_name}, list 3-4 main activities/things to do.
Based on: {summary[:300]}

Return as simple list (one activity per line, no bullets):
"""
            
            response = ask_spot(prompt, fallback_response="")
            if _is_ai_error_response(response):
                return ["Sightseeing", "Photography", "Local exploration"]
            activities = [
                clean_response_text(a.strip())
                for a in response.split('\n')
                if a.strip() and len(a.strip()) > 3
            ]
            return activities[:4]
        
        except Exception:
            return ["Sightseeing", "Photography", "Local exploration"]
    
    def _truncate_summary(self, summary: str, max_length: int = 180) -> str:
        """Truncate summary to reasonable length"""
        
        if len(summary) <= max_length:
            return summary
        
        truncated = summary[:max_length]
        # Find last complete sentence
        last_period = truncated.rfind('.')
        if last_period > 100:  # Ensure minimum length
            return truncated[:last_period + 1]
        
        return truncated + "..."
    
    def _merge_curated_place(self, place_info: dict, curated_place: dict | None) -> dict:
        """Firestore is authoritative for curated fields; Wikipedia fills omissions."""
        if not curated_place:
            return place_info
        location = curated_place.get("location") or curated_place.get("geoPoint") or {}
        for field in ("name", "description"):
            if curated_place.get(field):
                place_info[field] = curated_place[field]
        cover_image = curated_place.get("coverImage")
        if not place_info.get("image") and self._is_external_image(cover_image):
            place_info["image"] = curated_place["coverImage"]
        curated_images = [
            image for image in curated_place.get("images", [])
            if self._is_external_image(image)
        ]
        if not place_info.get("images") and curated_images:
            place_info["images"] = curated_images[:4]
        place_info["latitude"] = location.get("latitude", place_info.get("latitude"))
        place_info["longitude"] = location.get("longitude", place_info.get("longitude"))
        place_info["predefined_info"] = curated_place
        return place_info

    @staticmethod
    def _is_external_image(image_url: str | None) -> bool:
        """Exclude image-provider URLs that are no longer used by SPOT."""
        if not image_url:
            return False
        image_url = image_url.lower()
        return "wikimedia.org" not in image_url and "unsplash.com" not in image_url

    def _get_fallback_place_info(self, place_name: str, curated_place: dict | None = None) -> dict:
        """Return fallback info if Wikipedia fetch fails"""
        
        fallback = {
            "name": place_name,
            "image": None,
            "images": [],
            "description": "",
            "summary": f"Information about {place_name} is being loaded...",
            "highlights": ["Beautiful destination", "Worth visiting", "Unique experience"],
            "best_time": "Check local weather and seasons",
            "what_to_do": ["Explore the area", "Take photos", "Experience local culture"],
            "latitude": None,
            "longitude": None
        }
        return self._merge_curated_place(fallback, curated_place)


def extract_place_name(user_query: str) -> str:
    """
    Extract place name from user query
    Examples:
    - "Tell me about Munnar" -> "Munnar"
    - "What about taj mahal" -> "Taj Mahal"
    - "Define Niagara Falls" -> "Niagara Falls"
    """
    
    # These common requests do not need an AI call.  Calling Gemini here made a
    # transient provider failure look like a place name in the chat response.
    query = user_query.strip()
    direct_match = re.match(
        r"^(?:about|tell\s+me\s+(?:about\s+)?|define|what\s+is|info\s+on|show\s+me|"
        r"teach\s+me\s+(?:about\s+)?|explain|describe|history\s+of|guide\s+to)\s+(.+?)\s*[?.!]*$",
        query,
        re.IGNORECASE,
    )
    if direct_match:
        place_name = direct_match.group(1).strip()
        if len(place_name) > 2:
            return place_name

    try:
        from app.ai.gemini_service import ask_spot
        
        prompt = f"""
Extract the place name from this query. Return ONLY the place name, nothing else.

Examples:
"Tell me about Munnar" -> Munnar
"What is taj mahal" -> Taj Mahal
"Define niagara falls" -> Niagara Falls
"About kanyakumari" -> Kanyakumari

User query: {user_query}

Return just the place name:
"""
        
        place_name = ask_spot(prompt, fallback_response="").strip()
        return place_name if place_name and not _is_ai_error_response(place_name) else None
    
    except Exception:
        # Fallback: look for common place indicators
        indicators = ["about ", "tell me ", "define ", "what is ", "info on ", "show me "]
        query_lower = user_query.lower()
        
        for indicator in indicators:
            if indicator in query_lower:
                idx = query_lower.find(indicator)
                place = user_query[idx + len(indicator):].strip()
                # Clean up
                place = place.rstrip('?').strip()
                if place and len(place) > 2:
                    return place
        
        return None


def is_place_query(user_query: str) -> bool:
    """
    Detect if user is asking about a place
    
    Examples:
    - "Tell me about Munnar" -> True
    - "What is taj mahal" -> True
    - "Define waterfall" -> True
    - "Where are hotels" -> False
    """
    
    indicators = [
        "about ", "tell me ", "define ", "what is ", "info on ", "show me ",
        "teach me ", "explain ", "describe ", "history of ", "guide to "
    ]
    
    query_lower = user_query.lower()
    
    # Check for indicators
    for indicator in indicators:
        if indicator in query_lower:
            return True
    
    # Check for question patterns
    if "?" in user_query:
        question_words = ["what", "who", "which", "where", "when", "how"]
        if any(word in query_lower for word in question_words):
            # But not if it's "where are", "when is" for places (those are time/location queries)
            if not any(phrase in query_lower for phrase in ["where are", "when is", "how many"]):
                return True
    
    return False
