from collections.abc import Mapping

from google import genai
from google.genai import types
from app.ai.personality import SPOT_PERSONALITY
from app.config import GEMINI_API_KEY

PRIMARY_MODEL = "gemini-3.1-flash-lite"
FALLBACK_MODEL = "gemini-3.5-flash-lite"

try:
    if not GEMINI_API_KEY:
        raise RuntimeError("GEMINI_API_KEY is not configured")

    client = genai.Client(api_key=GEMINI_API_KEY)
except Exception as e:
    print(f"Warning: Gemini API not available: {e}")
    client = None


def _generate_content_with_fallback(prompt: str, **kwargs):
    """Use the fallback model when the primary model is rate-limited."""
    try:
        return client.models.generate_content(
            model=PRIMARY_MODEL,
            contents=prompt,
            **kwargs,
        )
    except Exception as error:
        if not _is_rate_limit_error(error):
            raise

        print(f"Gemini primary model limit reached; retrying with {FALLBACK_MODEL}: {error}")
        return client.models.generate_content(
            model=FALLBACK_MODEL,
            contents=prompt,
            **kwargs,
        )


def _is_rate_limit_error(error: Exception) -> bool:
    """Recognize quota and rate-limit failures without hiding other errors."""
    error_text = str(error).lower()
    return any(
        marker in error_text
        for marker in (
            "429",
            "quota",
            "rate limit",
            "rate_limit",
            "resource exhausted",
            "too many requests",
        )
    )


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

        response = _generate_content_with_fallback(final_prompt)

        result = response.text

        if not result or not result.strip():
            return fallback_response or user_prompt

        return result

    except Exception as e:
        print(f"Gemini API error: {e}")
        return fallback_response or "I couldn't process that request. Please try again."


def ask_spot_with_web_search(user_prompt: str, fallback_response: str | None = None) -> tuple[str, list[dict[str, str]]]:
    """Answer a time-sensitive question with Gemini's Google Search grounding.

    Sources are returned separately so the response layer can show one clear
    article link instead of relying on model-generated URLs.
    """
    if not client:
        return fallback_response or "I can't verify live updates right now.", []

    try:
        final_prompt = f"""
{SPOT_PERSONALITY}

{user_prompt}
"""
        response = _generate_content_with_fallback(
            final_prompt,
            config=types.GenerateContentConfig(
                tools=[types.Tool(google_search=types.GoogleSearch())]
            ),
        )
        result = (response.text or "").strip()
        if not result:
            return fallback_response or "I couldn't verify a live update right now.", []
        return result, _extract_grounded_sources(response)
    except Exception as e:
        print(f"Gemini web-search error: {e}")
        return fallback_response or "I couldn't verify a live update right now.", []


def _extract_grounded_sources(response) -> list[dict[str, str]]:
    """Extract unique web sources from a Gemini grounded response safely."""
    metadata = getattr(response, "grounding_metadata", None)
    if metadata is None:
        candidates = getattr(response, "candidates", None) or []
        first_candidate = candidates[0] if candidates else None
        metadata = getattr(first_candidate, "grounding_metadata", None)
    chunks = getattr(metadata, "grounding_chunks", None) if metadata else None
    sources: list[dict[str, str]] = []
    seen_urls: set[str] = set()

    for chunk in chunks or []:
        web = getattr(chunk, "web", None)
        if isinstance(chunk, Mapping):
            web = chunk.get("web", web)
        if not web:
            continue
        url = getattr(web, "uri", None)
        title = getattr(web, "title", None)
        if isinstance(web, Mapping):
            url = web.get("uri", url)
            title = web.get("title", title)
        if not isinstance(url, str) or not url.startswith(("https://", "http://")) or url in seen_urls:
            continue
        seen_urls.add(url)
        sources.append({"title": str(title or "Read the source"), "url": url})

    return sources


if __name__ == "__main__":
    answer = ask_spot(
        "Plan a 3-day trip to Goa under ₹20,000."
    )

    print(answer)
