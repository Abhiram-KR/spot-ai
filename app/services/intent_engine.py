from app.ai.gemini_service import ask_spot
import json

def detect_intent(user_query):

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

User Query:

{user_query}
"""

    response = ask_spot(prompt)

    return json.loads(response)