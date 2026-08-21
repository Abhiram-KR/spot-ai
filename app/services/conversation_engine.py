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
        "thank you",
        "thx"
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

        for word in self.GREETINGS:
            # Match complete phrases only. "hi" should not match inside a word.
            if re.search(r"\b" + re.escape(word) + r"\b", text):
                return "greeting"

        for word in self.THANKS:
            if word in text:
                return "thanks"

        for word in self.BYE:
            if word in text:
                return "bye"

        for word in self.HELP:
            if word in text:
                return "help"

        return "travel"
