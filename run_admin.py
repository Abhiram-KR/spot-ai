"""
Launch Yatra & SPOT AI Admin Web Portal.
Starts Uvicorn server and automatically opens http://localhost:8000/admin in default web browser.
"""

import sys
import os
import webbrowser
import threading
import time
import uvicorn

def open_browser():
    time.sleep(1.5)
    url = "http://localhost:8000/admin"
    print(f"\n[Spot AI Admin] Opening browser at {url} ...\n")
    try:
        webbrowser.open(url)
    except Exception as e:
        print(f"Notice: Could not automatically open browser: {e}")

if __name__ == "__main__":
    print("=" * 60)
    print("  YATRA & SPOT AI - DESTINATION ADMIN PORTAL")
    print("=" * 60)
    print("Room Database File: c:\\Users\\Abhiram KR\\AndroidStudioProjects\\Yatra\\app\\src\\main\\assets\\destinations_preloaded.json")
    print("Drawables Folder:   c:\\Users\\Abhiram KR\\AndroidStudioProjects\\Yatra\\app\\src\\main\\res\\drawable")
    print("Admin Portal URL:   http://localhost:8000/admin")
    print("Network URL:        http://<this-computer-ip>:8000/admin")
    print("=" * 60)

    # Launch browser in background thread
    threading.Thread(target=open_browser, daemon=True).start()

    # Start FastAPI server
    uvicorn.run("app.main:app", host="0.0.0.0", port=8000, reload=True)
