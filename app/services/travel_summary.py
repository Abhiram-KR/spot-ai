from google import genai
from app.config import GEMINI_API_KEY

client = genai.Client(api_key=GEMINI_API_KEY)


class TravelSummaryService:

    def generate(self, place, weather, wiki):

        prompt = f"""
You are SPOT AI, an intelligent travel assistant.

Travel Place:
Name: {place.name}
Address: {place.address}

Current Weather:
Temperature: {weather.temperature}°C
Condition: {weather.description}
Humidity: {weather.humidity}%

Wikipedia Information:
{wiki.summary}

Write a friendly travel guide.

Include:

1. Short introduction.
2. Whether today's weather is suitable.
3. Best visiting advice.
4. Safety tips.
5. A short recommendation.

Keep it under 200 words.
"""

        response = client.models.generate_content(
            model="gemini-3.5-flash",
            contents=prompt
        )

        return response.text