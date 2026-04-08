"""
Database setup and seeding for the Water Pollution Monitoring System.
Uses SQLite with aiosqlite for async operations.
"""

import sqlite3
import csv
import os

DB_PATH = os.path.join(os.path.dirname(__file__), "water_pollution.db")
DATA_DIR = os.path.join(os.path.dirname(__file__), "data")


def get_connection():
    """Get a synchronous SQLite connection."""
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    """Initialize database tables."""
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS locations (
            id INTEGER PRIMARY KEY,
            name TEXT NOT NULL,
            latitude REAL NOT NULL,
            longitude REAL NOT NULL,
            type TEXT NOT NULL
        )
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS water_data (
            id INTEGER PRIMARY KEY,
            location_id INTEGER NOT NULL,
            pH REAL NOT NULL,
            turbidity REAL NOT NULL,
            dissolved_oxygen REAL NOT NULL,
            timestamp TEXT NOT NULL,
            FOREIGN KEY (location_id) REFERENCES locations(id)
        )
    """)

    conn.commit()
    conn.close()


def seed_db():
    """Seed database from CSV files if tables are empty."""
    conn = get_connection()
    cursor = conn.cursor()

    # Check if data already exists
    cursor.execute("SELECT COUNT(*) FROM locations")
    if cursor.fetchone()[0] > 0:
        conn.close()
        return

    # Seed locations
    locations_csv = os.path.join(DATA_DIR, "locations.csv")
    with open(locations_csv, "r", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        for row in reader:
            cursor.execute(
                "INSERT INTO locations (id, name, latitude, longitude, type) VALUES (?, ?, ?, ?, ?)",
                (int(row["id"]), row["name"], float(row["latitude"]),
                 float(row["longitude"]), row["type"])
            )

    # Seed water data
    water_csv = os.path.join(DATA_DIR, "water_data.csv")
    with open(water_csv, "r", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        for row in reader:
            cursor.execute(
                "INSERT INTO water_data (id, location_id, pH, turbidity, dissolved_oxygen, timestamp) VALUES (?, ?, ?, ?, ?, ?)",
                (int(row["id"]), int(row["location_id"]), float(row["pH"]),
                 float(row["turbidity"]), float(row["dissolved_oxygen"]),
                 row["timestamp"])
            )

    conn.commit()
    conn.close()
    print(f"✅ Database seeded successfully at {DB_PATH}")


if __name__ == "__main__":
    init_db()
    seed_db()
