from app.terminal.terminal_ui import banner, thinking
from app.terminal.response_builder import build_response

from app.core.orchestrator import SpotCore

spot = SpotCore()


def start_chat():

    banner()

    while True:

        query = input("🧑 You : ")

        if query.lower() == "exit":
            print("\n👋 Goodbye! Have a safe journey.")
            break

        thinking()

        response = spot.process(query)

        build_response(str(response))