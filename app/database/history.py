from app.database.database import get_connection


class HistoryRepository:

    def save_trip(
        self,
        place_name,
        visit_date,
        budget,
        rating,
        weather,
        travel_style,
        experience,
        favorite=False
    ):

        conn = get_connection()

        cursor = conn.cursor()

        cursor.execute(
            """
            INSERT INTO trip_history(
                place_name,
                visit_date,
                budget,
                rating,
                weather,
                travel_style,
                experience,
                favorite
            )
            VALUES(?,?,?,?,?,?,?,?)
            """,
            (
                place_name,
                visit_date,
                budget,
                rating,
                weather,
                travel_style,
                experience,
                int(favorite)
            )
        )

        conn.commit()

        conn.close()