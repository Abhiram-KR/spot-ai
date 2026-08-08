from app.core.orchestrator import SpotCore

spot = SpotCore()

response = spot.process(
    "Show hotels near Mysore"
)

print(response)