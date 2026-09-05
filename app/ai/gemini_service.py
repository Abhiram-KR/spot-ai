from google import genai
from google.genai import types
from app.ai.personality import SPOT_PERSONALITY
from app.config import GEMINI_API_KEY

try:
    if not GEMINI_API_KEY:
        raise RuntimeError("GEMINI_API_KEY is not configured")

    client = genai.Client(api_key=GEMINI_API_KEY)
except Exception as e:
    print(f"Warning: Gemini API not available: {e}")
    client = None


def ask_spot(user_prompt, fallback_response=None):
    """
    Ask SPOT AI a question using Gemini API.
    """

    if not client:
        return fallback_response or "Sorry, I'm having trouble connecting. Please try again."

    try:
        final_prompt = f"""
{SPOT_PERSONALITY}

User Request:
{user_prompt}
"""

        response = client.models.generate_content(
            model="gemini-2.5-flash",
            contents=final_prompt,
            config=types.GenerateContentConfig(
                tools=[types.Tool(google_search=types.GoogleSearch())]
            )
        )

        result = response.text

        if not result or not result.strip():
            return fallback_response or user_prompt

        return result

    except Exception as e:
        print(f"Gemini API error: {e}")
        return fallback_response or "I couldn't process that request. Please try again."


if __name__ == "__main__":
    answer = ask_spot(
        "Plan a 3-day trip to Goa under ₹20,000."
    )

    print(answer)