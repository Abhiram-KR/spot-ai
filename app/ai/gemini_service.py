from google import genai
from app.ai.personality import SPOT_PERSONALITY

client = genai.Client(api_key="AQ.Ab8RN6InbZVIbJfdBLLmBlSbxQE59tnkvKppFSNRQ3FkVZlYJw")

def ask_spot(user_prompt):

    final_prompt = f"""
{SPOT_PERSONALITY}

User Request:
{user_prompt}
"""

    response = client.models.generate_content(
        model="gemini-3.5-flash",
        contents=final_prompt
    )

    return response.text
if __name__ == "__main__":

    answer = ask_spot(
        "Plan a 3-day trip to Goa under ₹20,000."
    )

    print(answer)

