from app.database.database import get_connection


def create_tables():

    conn = get_connection()

    cursor = conn.cursor()

    cursor.execute("""
    CREATE TABLE IF NOT EXISTS trip_history(

        id INTEGER PRIMARY KEY AUTOINCREMENT,

        place_name TEXT,

        visit_date TEXT,

        budget REAL,

        rating INTEGER,

        weather TEXT,

        travel_style TEXT,

        experience TEXT,

        favorite INTEGER DEFAULT 0
    )
    """)

    conn.commit()

    conn.close()