import re

from app.ai.gemini_service import ask_spot
from app.connectors.weather_client import WeatherClient
from app.models.weather import Weather
from app.services.conversation_context import ConversationContext


class ResponseGenerator:
    """Generate natural, varied responses using AI instead of fixed templates"""
    
    def __init__(self):
        self.weather_client = WeatherClient()
        self.context = ConversationContext()
    
    def generate_travel_response(
        self, location: str, category: str, places: list, user_query: str = ""
    ) -> str:
        """Generate a natural response for travel searches"""
        
        places_text = self._format_places(places)
        
        is_hotel_search = any(
            word in category.lower()
            for word in ("hotel", "stay", "accommodation", "resort", "lodge")
        )
        hotel_instructions = f"""
This is a hotel/stay request. Do NOT start with "Hello", "Hi", an introduction, or an offer to help.

Use this response structure:
Here are a few stays in {location}:
🏨 Hotel name — rating (only if supplied), area/address, and a concise facility or description only when it is supplied in the results.

List only 2-3 stays. Never invent prices, cheap/expensive labels, facilities, ratings, or availability. Say that availability needs date confirmation only if the user asks about availability.

User's current request: "{user_query}"
Recent context:
{self.context.get_context_summary()}

Finish with one short, natural question for ONLY the information still missing from the current request or recent context: check-in/check-out dates, number of guests, and nightly budget. For example: "Share your dates, number of guests, and budget per night, and I’ll narrow these down for your trip." Do not ask again for information the user has already provided.
""" if is_hotel_search else ""

        prompt = f"""
You are SPOT AI, a friendly travel assistant. User is asking about {category} in {location}.

I found {len(places)} results:
{places_text}

Generate a focused response that:
1. Mentions 2-3 top places with brief descriptions
2. Include relevant emoji (🏨 for hotels, 🍴 for restaurants, 🏛️ for attractions)
3. Keep it SHORT and concise
4. Do not start with a greeting or introduce SPOT.
5. Format: 1. Emoji **Place name** — one-line description
6. Use Markdown bold only for the place name.
{hotel_instructions}

Example format:
1. 🏨 **Hotel Name** — Great location with amazing views
2. 🍴 **Restaurant Name** — Best local cuisine in town
3. 🏛️ **Attraction Name** — Historical landmark worth visiting
"""
        
        return ask_spot(prompt)
    
    def generate_weather_response(self, location: str, latitude: float, longitude: float) -> str:
        """Generate a CONCISE weather response with ONLY weather info and emojis"""
        
        try:
            weather = self.weather_client.get_weather(latitude, longitude)
        except Exception as e:
            return f"🌐 Can't fetch weather for {location}. Try again later."
        
        weather_summary = self._format_weather(weather)
        
        prompt = f"""
You are SPOT AI. User asked about weather in {location}.

Current Weather:
{weather_summary}

Generate a SHORT response with ONLY weather information:
1. Current temperature and condition (emoji + temp + feeling)
2. One line about how it feels for activities
3. One safety tip if needed
4. NO extra information, NO recommendations beyond weather
5. Use emojis: ☀️ sunny, 🌧️ rainy, 🌫️ foggy, 🌡️ hot/cold, 💨 windy
6. Keep it 2-3 lines maximum

Example:
☀️ 28°C - Sunny and warm, perfect beach weather
💨 Wind: 5 m/s, 65% humidity
Stay hydrated and wear sunscreen
"""
        
        return ask_spot(prompt)
    
    def generate_safety_response(self, location: str) -> str:
        """Generate concise safety tips for the location"""
        
        context = self.context.get_context_summary()
        
        prompt = f"""
You are SPOT AI. User is asking about safety in {location}.

{context}

Provide BRIEF safety tips (3-4 bullet points):
- Health precautions
- Local transport safety
- Emergency tips
- Cultural awareness

Use emojis: 🛡️ safety, ⚠️ warning, 🏥 health, 📞 emergency
Keep it SHORT and practical. No markdown symbols.
"""
        
        return ask_spot(prompt)
    
    def generate_conversational_response(self, query: str) -> str:
        """Generate context-aware conversational response"""

        if self._is_greeting(query):
            return "Hi! 🌍 Ready to explore? Try: hotels, places to visit, or a trip plan."
        
        context = self.context.get_context_summary()
        
        prompt = f"""
You are SPOT AI, a friendly and highly intelligent travel assistant.

{context}

User said: "{query}"

Respond naturally and warmly:
1. If it's about a location (weather, places, tips), use the last location context if not specified.
2. If it's about current affairs, a disaster (like a landslide), or a holiday, USE YOUR GOOGLE SEARCH TOOL to find the latest real-time information. Keep the summary short (2-3 sentences), and ALWAYS include a link to read more at the end (format: `[Read more ↗](URL)`).
3. Use relevant emojis.
4. Keep the overall response concise and do not begin with a greeting or an introduction.
5. No markdown symbols except for bolding and links.
6. For any hotel, stay, resort, lodge, or accommodation request: first give mini details for 2-3 suitable stays when available, then ask only for missing dates, guest count, and nightly budget. Do not invent prices, facilities, or availability.

If user asks "Which is best spot to visit right now?" and last location is Munnar, assume they mean Munnar.
If user asks "Budget friendly hotels?" and last location is Munnar, assume they're looking in Munnar.
"""
        
        return ask_spot(prompt)

    @staticmethod
    def _is_greeting(query: str) -> bool:
        """Return true for a standalone greeting, not a travel request."""
        normalized = " ".join(query.lower().strip().split()).strip("!.,? ")
        greetings = {
            "hi", "hello", "hey", "hai", "good morning", "good afternoon",
            "good evening", "hi spot", "hello spot", "hey spot", "hai spot",
        }
        return normalized in greetings
    
    def generate_weather_focused_response(self, location: str, latitude: float, longitude: float) -> str:
        """Generate ULTRA-CONCISE weather-only response"""
        
        try:
            weather = self.weather_client.get_weather(latitude, longitude)
        except Exception:
            return f"🌐 Weather data unavailable for {location}"
        
        # Map weather to emoji and interpretation
        emoji = self._get_weather_emoji(weather.weather)
        feeling = self._interpret_weather(weather)
        
        trip_assessment, safety_tip, urgent = self._assess_trip_weather(weather)
        safety_text = f"**{safety_tip}**" if urgent else safety_tip
        return (
            f"{emoji} {weather.temperature:.1f}°C — {feeling}\n"
            f"{trip_assessment} {safety_text}"
        )

    def _assess_trip_weather(self, weather: Weather) -> tuple[str, str, bool]:
        """Return a brief suitability assessment based on live weather data."""
        condition = weather.weather.lower()

        if "thunder" in condition or "storm" in condition:
            return "Not ideal for outdoor travel.", "Avoid open areas and water.", True
        if "rain" in condition or "drizzle" in condition:
            return "Okay with a rain plan.", "Carry an umbrella; avoid waterlogged roads.", True
        if weather.temperature >= 38:
            return "Not ideal during midday.", "Hydrate and avoid direct midday sun.", True
        if weather.temperature <= 10:
            return "Fine with warm layers.", "Wear a warm jacket.", False
        if weather.wind_speed > 15:
            return "Fine, but windy outdoors.", "Secure hats and loose belongings.", False

        return "Good for outdoor plans.", "Use sunscreen and carry water.", False
    
    def _get_weather_emoji(self, weather: str) -> str:
        """Map weather condition to emoji"""
        weather_lower = weather.lower()
        
        emoji_map = {
            'sunny': '☀️',
            'clear': '☀️',
            'cloudy': '☁️',
            'overcast': '☁️',
            'rainy': '🌧️',
            'rain': '🌧️',
            'drizzle': '🌦️',
            'thunderstorm': '⛈️',
            'snow': '❄️',
            'mist': '🌫️',
            'foggy': '🌫️',
            'fog': '🌫️',
        }
        
        for key, emoji in emoji_map.items():
            if key in weather_lower:
                return emoji
        
        return '🌤️'  # Default
    
    def _interpret_weather(self, weather: Weather) -> str:
        """Generate a two-word-style temperature and condition description."""
        
        temp = weather.temperature
        condition = weather.weather.lower()
        humidity = weather.humidity
        
        if temp > 30:
            feeling = "Hot"
        elif temp > 20:
            feeling = "Warm"
        elif temp > 10:
            feeling = "Cool"
        else:
            feeling = "Cold"
        
        if 'thunder' in condition or 'storm' in condition:
            condition_label = "Stormy"
        elif 'rain' in condition or 'drizzle' in condition:
            condition_label = "Showers"
        elif 'cloud' in condition or 'overcast' in condition:
            condition_label = "Cloudy"
        elif 'clear' in condition or 'sunny' in condition:
            condition_label = "Clear"
        elif 'fog' in condition or 'mist' in condition:
            condition_label = "Misty"
        else:
            condition_label = weather.weather.title()

        details = [feeling, condition_label]
        if humidity > 75:
            details.append("Humid")
        if weather.wind_speed > 15:
            details.append("Windy")
        return ", ".join(details)
    
    def _format_places(self, places: list) -> str:
        """Format places list into readable text"""
        if not places:
            return "No places found."
        
        formatted = []
        for i, place in enumerate(places[:5], 1):
            name = getattr(place, 'name', 'Unknown')
            rating = getattr(place, 'rating', None)
            address = getattr(place, 'address', 'Address not available')
            description = getattr(place, 'description', None)
            details = f" - {description}" if description else ""
            
            if rating:
                formatted.append(f"{i}. {name} (Rating: {rating}/5) - {address}{details}")
            else:
                formatted.append(f"{i}. {name} - {address}{details}")
        
        return "\n".join(formatted)
    
    def _format_weather(self, weather: Weather) -> str:
        """Format weather data into readable text"""
        
        return f"""
Temperature: {weather.temperature}°C
Feels Like: {weather.feels_like}°C
Condition: {weather.description}
Humidity: {weather.humidity}%
Wind Speed: {weather.wind_speed} m/s
"""


def clean_response_text(text: str) -> str:
    """Remove markdown symbols from response text"""
    
    if not text:
        return text
    
    # Remove markdown symbols but keep emojis
    replacements = [
        ('##', ''),
        ('###', ''),
        ('####', ''),
        ('#####', ''),
        ('######', ''),
        ('__', ''),
        ('~~', ''),
        ('`', ''),
    ]
    
    result = text
    for old, new in replacements:
        result = result.replace(old, new)

    # Generated answers should begin with useful content, not a generic
    # salutation or SPOT self-introduction.
    result = re.sub(r"^\s*hello[!,.]?\s*", "", result, flags=re.IGNORECASE)
    return re.sub(
        r"^\s*(?:i\s*(?:am|'m|’m)\s+spot(?:\s+ai)?"
        r"(?:,?\s*(?:your|the)\s+(?:yatra\s+)?travel\s+assistant)?"
        r"[,!.]?\s*)",
        "",
        result,
        flags=re.IGNORECASE,
    )

