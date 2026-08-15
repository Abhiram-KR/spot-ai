"""
Conversation Context Manager - Tracks conversation history and last mentioned location
"""

class ConversationContext:
    """Maintains conversation state across multiple queries"""
    
    _instance = None
    
    def __new__(cls):
        """Singleton pattern - only one instance"""
        if cls._instance is None:
            cls._instance = super().__new__(cls)
            cls._instance._initialized = False
        return cls._instance
    
    def __init__(self):
        if self._initialized:
            return
        
        self.last_location = None
        self.last_category = None
        self.conversation_history = []
        self._initialized = True
    
    def update_location(self, location: str):
        """Update the last mentioned location"""
        if location and location.strip():
            self.last_location = location.strip()
    
    def update_category(self, category: str):
        """Update the last mentioned category"""
        if category and category.strip():
            self.last_category = category.strip()
    
    def get_last_location(self) -> str:
        """Get the last mentioned location"""
        return self.last_location
    
    def get_last_category(self) -> str:
        """Get the last mentioned category"""
        return self.last_category
    
    def add_to_history(self, user_query: str, bot_response: str, location: str = None, category: str = None):
        """Add interaction to conversation history"""
        self.conversation_history.append({
            "user_query": user_query,
            "bot_response": bot_response,
            "location": location,
            "category": category
        })
        
        # Keep only last 5 exchanges to save memory
        if len(self.conversation_history) > 5:
            self.conversation_history = self.conversation_history[-5:]
    
    def reset(self):
        """Reset conversation context"""
        self.last_location = None
        self.last_category = None
        self.conversation_history = []
    
    def get_context_summary(self) -> str:
        """Get a summary of conversation context for AI prompts"""
        summary = ""
        if self.last_location:
            summary += f"Last mentioned location: {self.last_location}\n"
        if self.last_category:
            summary += f"Last mentioned category: {self.last_category}\n"
        
        if self.conversation_history:
            summary += "\nRecent conversation:\n"
            for i, exchange in enumerate(self.conversation_history[-2:], 1):  # Last 2 exchanges
                summary += f"{i}. User: {exchange['user_query']}\n"
        
        return summary
