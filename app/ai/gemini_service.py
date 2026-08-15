from google import genai
from app.ai.personality import SPOT_PERSONALITY

try:
    client = genai.Client(api_key="AQ.Ab8RN6InbZVIbJfdBLLmBlSbxQE59tnkvKppFSNRQ3FkVZlYJw")
except Exception as e:
    print(f"Warning: Gemini API not available: {e}")
    client = None


def ask_spot(user_prompt, fallback_response=None):
    """
    Ask SPOT AI a question using Gemini API
    
    Args:
        user_prompt: The question or request
        fallback_response: Optional fallback if API fails
    
    Returns:
        Response text or fallback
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
            model="gemini-3.1-flash-lite",
            contents=final_prompt
        )

        result = response.text
        
        # Check for empty response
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
