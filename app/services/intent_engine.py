import json
import re
from datetime import datetime

from app.ai.gemini_service import ask_spot
from app.services.conversation_context import ConversationContext
from app.services.place_info_service import is_place_query, extract_place_name

def detect_intent(user_query):
    """Detect intent from user query with conversation context"""

    context = ConversationContext()
    last_location = context.get_last_location()
    weather_location = extract_weather_location(user_query)
    if weather_location is not None:
        return {
            "intent": "weather_check",
            "location": weather_location or last_location or "",
            "category": "",
            "date": "",
            "budget": "",
            "travel_style": "",
            "preference": ""
        }

    holiday_location = extract_holiday_location(user_query) or last_location or ""
    if is_holiday_query(user_query):
        return {
            "intent": "holiday_check",
            "location": holiday_location,
            "category": "",
            "date": "",
            "budget": "",
            "travel_style": "",
            "preference": ""
        }

    if is_live_update_query(user_query):
        return {
            "intent": "live_travel_update",
            "location": extract_live_update_location(user_query) or last_location or "",
            "category": "",
            "date": "",
            "budget": "",
            "travel_style": "",
            "preference": ""
        }

    place_search = extract_place_search(user_query)
    if place_search:
        return {
            "intent": "search_places",
            "location": place_search,
            "category": "attractions",
            "date": "",
            "budget": "",
            "travel_style": "",
            "preference": ""
        }

    # First check if it's a place info query
    if is_place_query(user_query):
        place_name = extract_place_name(user_query)
        if place_name:
            return {
                "intent": "place_info",
                "location": place_name,
                "category": "",
                "date": "",
                "budget": "",
                "travel_style": "",
                "preference": ""
            }
    
    context_hint = ""
    if last_location:
        context_hint = f"\nNote: The last mentioned location was {last_location}. If user is asking a follow-up without specifying location, assume they mean {last_location}."

    prompt = f"""
    You are an Intent Detection AI.

    Analyze the user's query.

    Return ONLY valid JSON.

    Supported intents:
    - search_places
    - plan_trip
    - budget_estimation
    - weather_check
    - safety_advice
    - general_chat
    - save_trip

    JSON Format:
    {{
        "intent":"",
        "location":"",
        "category":"",
        "date":"",
        "budget":"",
        "travel_style": "",
        "preference": ""
    }}

    {context_hint}

    User Query:
    {user_query}
"""

    try:
        response = ask_spot(prompt)
        intent = json.loads(response)
    except Exception:
        # Fallback to general_chat if parsing fails
        intent = {
            "intent": "general_chat",
            "location": "",
            "category": "",
            "date": "",
            "budget": "",
            "travel_style": "",
            "preference": ""
        }
    
    if not intent.get("date"):
        intent["date"] = extract_date_range(user_query)

    if not intent.get("budget"):
        intent["budget"] = extract_budget(user_query)

    # If location is empty but we have a last location, use it for follow-up questions
    if not intent.get("location") and last_location:
        if intent["intent"] in ["search_places", "weather_check", "safety_advice", "plan_trip", "budget_estimation"]:
            intent["location"] = last_location
    
    return intent


def extract_weather_location(query: str) -> str | None:
    """Recognize direct weather questions before they reach general chat."""
    if not query:
        return None

    match = re.search(
        r"\b(?:weather|wheather|wether|temperature|forecast)\b\s*(?:in|at|for)?\s*(.*)",
        query,
        re.IGNORECASE,
    )
    if not match:
        return None

    location = match.group(1).strip(" ?!.,")
    if location.lower() in {"", "now", "today", "there", "here"}:
        return ""
    return location


def is_holiday_query(query: str) -> bool:
    """Recognise public-holiday questions without depending on the language model."""
    normalized = query.lower()
    return any(term in normalized for term in ("public holiday", "bank holiday", "holiday today", "is today a holiday"))


def extract_holiday_location(query: str) -> str | None:
    """Extract the jurisdiction in a question such as 'holiday today in Kerala'."""
    match = re.search(
        r"\b(?:holiday|holidays)\b.*?\b(?:in|at|for)\s+([A-Za-z][A-Za-z .'-]{1,80}?)(?:\s+(?:today|now))?[?!.,]*$",
        query,
        re.IGNORECASE,
    )
    return match.group(1).strip(" ?!.,") if match else None


def is_live_update_query(query: str) -> bool:
    """Route time-sensitive safety and disruption questions to grounded search."""
    normalized = query.lower()
    live_terms = (
        "current", "latest", "live update", "situation", "incident", "disaster",
        "landslide", "landslide", "flood", "earthquake", "cyclone", "storm",
        "protest", "unrest", "curfew", "road closure", "closed now",
        "travel advisory", "emergency", "outbreak", "strike", "after the",
    )
    return any(term in normalized for term in live_terms)


def extract_live_update_location(query: str) -> str | None:
    """Best-effort location extraction for common current-affairs phrasing."""
    patterns = (
        r"\bhow\s+(?:is\s+)?the\s+situation\s+now\s+(?:in|at|for)\s+([A-Za-z][A-Za-z .'-]{1,80}?)(?:\s+(?:incident|disaster|landslide|flood|earthquake|cyclone|storm))?\b",
        r"\bhow(?:'s|\s+is)?\s+(?:the\s+)?([A-Za-z][A-Za-z .'-]{1,80}?)\s+(?:now|after|situation)\b",
        r"\b(?:in|at|for|about)\s+([A-Za-z][A-Za-z .'-]{1,80}?)(?:\s+(?:now|today|after|following|during)|[?!.,]|$)",
    )
    for pattern in patterns:
        match = re.search(pattern, query, re.IGNORECASE)
        if match:
            location = match.group(1).strip(" ?!.,")
            location = re.sub(
                r"\s+(?:incident|disaster|landslide|flood|earthquake|cyclone|storm)$",
                "",
                location,
                flags=re.IGNORECASE,
            )
            return location.strip(" ?!.,")
    return None


def extract_place_search(query: str) -> str | None:
    """Recognize common 'best places to visit' searches without AI parsing."""
    if not query:
        return None

    match = re.search(
        r"\b(?:best\s+)?(?:place|places|spot|spots|attraction|attractions|"
        r"tourist\s+place|tourist\s+places)\s*(?:to\s+visit)?\s*"
        r"(?:in|at|near)\s+(.+)",
        query,
        re.IGNORECASE,
    )
    return match.group(1).strip(" ?!.,") if match else None


def extract_date_range(query: str) -> str:
    """Extract a trip date range from the user query."""
    if not query:
        return ""

    month_names = {
        'jan': 1, 'january': 1,
        'feb': 2, 'february': 2,
        'mar': 3, 'march': 3,
        'apr': 4, 'april': 4,
        'may': 5,
        'jun': 6, 'june': 6,
        'jul': 7, 'july': 7,
        'aug': 8, 'august': 8,
        'sep': 9, 'september': 9,
        'oct': 10, 'october': 10,
        'nov': 11, 'november': 11,
        'dec': 12, 'december': 12,
    }

    patterns = [
        r"\b([A-Za-z]+)\s+(\d{1,2})(?:st|nd|rd|th)?\s*(?:to|until|through|-)\s*(\d{1,2})(?:st|nd|rd|th)?\b",
        r"\b(\d{1,2})(?:st|nd|rd|th)?\s*(?:to|until|through|-)\s*(\d{1,2})(?:st|nd|rd|th)?\s+([A-Za-z]+)\b",
        r"\b(from|between)\s+([A-Za-z]+)\s+(\d{1,2})(?:st|nd|rd|th)?\s*(?:to|and|until|through)\s+([A-Za-z]+)?\s*(\d{1,2})(?:st|nd|rd|th)?\b",
        r"\b([A-Za-z]+)\s+(\d{1,2})(?:st|nd|rd|th)?\b"
    ]

    for pattern in patterns:
        match = re.search(pattern, query, re.IGNORECASE)
        if not match:
            continue

        groups = [g for g in match.groups() if g]
        if len(groups) == 3 and groups[0].isalpha():
            month_text, start_day, end_day = groups
            month = month_names.get(month_text.lower())
            if month:
                year = datetime.now().year
                try:
                    start = datetime(year, month, int(start_day))
                    end = datetime(year, month, int(end_day))
                except ValueError:
                    continue
                if end < start:
                    end = datetime(year, month, int(end_day))
                return f"{start.date().isoformat()} to {end.date().isoformat()}"

        if len(groups) == 3 and groups[2].isalpha():
            start_day, end_day, month_text = groups
            month = month_names.get(month_text.lower())
            if month:
                year = datetime.now().year
                try:
                    start = datetime(year, month, int(start_day))
                    end = datetime(year, month, int(end_day))
                except ValueError:
                    continue
                return f"{start.date().isoformat()} to {end.date().isoformat()}"

        if len(groups) == 5:
            _, start_month_text, start_day, end_month_text, end_day = groups
            start_month = month_names.get(start_month_text.lower())
            end_month = month_names.get(end_month_text.lower()) if end_month_text else start_month
            if start_month and end_month:
                year = datetime.now().year
                try:
                    start = datetime(year, start_month, int(start_day))
                    end = datetime(year, end_month, int(end_day))
                except ValueError:
                    continue
                return f"{start.date().isoformat()} to {end.date().isoformat()}"

        if len(groups) == 2 and groups[0].isalpha():
            month_text, day = groups
            month = month_names.get(month_text.lower())
            if month:
                year = datetime.now().year
                try:
                    single = datetime(year, month, int(day))
                except ValueError:
                    continue
                return single.date().isoformat()

    return ""


def extract_budget(query: str) -> str:
    """Extract a budget number from the user query."""
    if not query:
        return ""

    money_match = re.search(r"(\d{1,3}(?:[\,\d]{3})*(?:\.\d+)?)\s*(?:rs|₹|rupees|inr)\b", query, re.IGNORECASE)
    if not money_match:
        money_match = re.search(r"budget\s*(?:of|is|=)?\s*(\d{1,3}(?:[\,\d]{3})*(?:\.\d+)?)\b", query, re.IGNORECASE)

    if money_match:
        amount = money_match.group(1).replace(",", "")
        return f"{amount} INR"

    return ""
