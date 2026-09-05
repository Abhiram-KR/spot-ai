import re


class ConversationEngine:

    GREETINGS = [
        "hi",
        "hello",
        "hey",
        "hai",
        "good morning",
        "good evening",
        "good afternoon"
    ]

    THANKS = [
        "thanks",
        "thank you"
    ]

    BYE = [
        "bye",
        "goodbye",
        "see you"
    ]

    HELP = [
        "help",
        "what can you do",
        "commands"
    ]


    def detect(self, text):
        text = text.lower().strip()

        def contains_exact_word(words_list, search_text):
            for w in words_list:
                # Use regex to match exact word boundary
                if re.search(r'\b' + re.escape(w) + r'\b', search_text):
                    return True
            return False
            
        # If the text is very long (like a prompt from Travel History), 
        # it's definitely a travel query, not just a simple greeting.
        if len(text) > 40:
            return "travel"

        if contains_exact_word(self.GREETINGS, text):
            return "greeting"

        if contains_exact_word(self.THANKS, text):
            return "thanks"

        if contains_exact_word(self.BYE, text):
            return "bye"

        if contains_exact_word(self.HELP, text):
            return "help"

        return "travel"