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

        try:
            response = spot.process(query)
            
            # Handle TravelResponse objects
            if hasattr(response, 'answer') and response.answer:
                build_response(response.answer)
            elif hasattr(response, 'summary') and response.summary:
                build_response(response.summary)
            elif hasattr(response, '__dict__'):
                # Fallback for dataclass objects
                build_response(str(response))
            else:
                # Fallback for dict or string responses
                build_response(str(response) if response else "No response available")
        except Exception as e:
            build_response(f"Error processing request: {str(e)}\n\nPlease try again.")