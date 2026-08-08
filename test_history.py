from app.database.history import HistoryRepository

history = HistoryRepository()

history.save_trip(
    place_name="Mysore Palace",
    visit_date="2026-08-07",
    budget=2400,
    rating=5,
    weather="Cloudy",
    travel_style="Family",
    experience="Amazing palace lighting",
    favorite=True
)

print("Trip Saved!")