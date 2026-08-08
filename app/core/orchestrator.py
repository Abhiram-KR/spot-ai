from app.services.intent_engine import detect_intent
from app.workflows.search_workflow import SearchWorkflow
from app.services.conversation_engine import ConversationEngine

class SpotCore:

    def __init__(self):
        self.search = SearchWorkflow()
        self.chat = ConversationEngine()

    def process(self, user_query: str):

        # First handle simple conversational intents (greeting, thanks, bye, help)
        conversation = self.chat.detect(user_query)

        if conversation == "greeting":

            return """
👋 Hello!

I'm SPOT AI.

Your intelligent travel companion.

I can help you with:

🏨 Hotels
🍴 Restaurants
🌍 Tourist Attractions
🌦 Weather
💰 Budget
🛡 Safety Tips
📅 Trip Planning

Where would you like to travel today?
"""

        elif conversation == "thanks":

            return "😊 You're welcome! Happy to help."

        elif conversation == "bye":

            return "👋 Goodbye! Have a safe journey."

        elif conversation == "help":

            return """
Available commands

• Hotels near Mysore

• Restaurants near Ooty

• Waterfalls near Coorg

• Weather in Bangalore

• Plan a trip to Goa
"""

        # Fallback to intent detection
        intent = detect_intent(user_query)

        if intent["intent"] == "search_places":

            return self.search.execute(
                location=intent["location"],
                category=intent["category"],
                user_query=user_query
            )

        return {
            "success": False,
            "message": "Intent not supported yet."
        }