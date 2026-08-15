from app.services.response_generator import clean_response_text


def build_response(text):
    """Build and display response with null-checks and markdown cleanup"""
    
    print("🤖 SPOT:\n")
    
    # Check if text is None or empty
    if text is None:
        print("(No response available)")
    else:
        # Convert to string if necessary and safely display
        display_text = str(text).strip() if text else "(No response available)"
        # Clean markdown symbols from response
        display_text = clean_response_text(display_text)
        print(display_text)

    print("\n" + "-" * 60)