import sqlite3

DATABASE_NAME = "travel_history.db"


def get_connection():
    return sqlite3.connect(DATABASE_NAME)