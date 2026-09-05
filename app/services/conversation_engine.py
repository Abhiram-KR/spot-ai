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

    IDENTITY = [
        "what is your name",
        "what's your name",
        "who are you",
        "your name",
    ]

    WELLBEING = [
        "how are you",
        "how are u",
        "are you okay",
    ]

    COMPLIMENTS = [
        "good job",
        "well done",
        "that's excellent",
        "thats excellent",
        "that's nice",
        "thats nice",
        "you are helpful",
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

        if contains_exact_word(self.IDENTITY, text):
            return "identity"

        if contains_exact_word(self.WELLBEING, text):
            return "wellbeing"

        if contains_exact_word(self.COMPLIMENTS, text):
            return "compliment"

        if contains_exact_word(self.GREETINGS, text):
            return "greeting"

        if contains_exact_word(self.THANKS, text):
            return "thanks"

        if contains_exact_word(self.BYE, text):
            return "bye"

        if contains_exact_word(self.HELP, text):
            return "help"

        return "travel"
