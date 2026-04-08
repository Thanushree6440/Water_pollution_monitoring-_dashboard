"""
Water Pollution Monitoring System — FastAPI Backend
Serves the frontend and provides REST APIs for locations, water data, and analytics.
"""

from fastapi import FastAPI, HTTPException
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from contextlib import asynccontextmanager
import sqlite3
import random
from datetime import datetime

from database import init_db, seed_db, get_connection, DB_PATH
from pollution_logic import classify_water


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Initialize and seed database on startup."""
    init_db()
    seed_db()
    print("🌊 Water Pollution Monitoring System started!")
    yield
    print("👋 Shutting down...")


app = FastAPI(
    title="Water Pollution Monitoring System",
    description="API for monitoring water quality across Indian lakes and rivers",
    version="1.0.0",
    lifespan=lifespan,
)

# Mount static files
app.mount("/static", StaticFiles(directory="static"), name="static")


@app.get("/")
async def root():
    """Serve the main frontend page."""
    return FileResponse("static/index.html")


@app.get("/api/locations")
async def get_locations():
    """
    Get all monitoring locations with their latest water quality status.
    Returns location info + pollution classification for map markers.
    """
    conn = get_connection()
    cursor = conn.cursor()

    # Get all locations
    cursor.execute("SELECT * FROM locations ORDER BY id")
    locations = [dict(row) for row in cursor.fetchall()]

    # For each location, get the latest reading and classify
    result = []
    for loc in locations:
        cursor.execute("""
            SELECT pH, turbidity, dissolved_oxygen, timestamp
            FROM water_data
            WHERE location_id = ?
            ORDER BY timestamp DESC
            LIMIT 1
        """, (loc["id"],))
        latest = cursor.fetchone()

        if latest:
            latest = dict(latest)
            classification = classify_water(
                latest["pH"], latest["turbidity"], latest["dissolved_oxygen"]
            )
            result.append({
                **loc,
                "latest_reading": latest,
                "classification": classification,
            })
        else:
            result.append({
                **loc,
                "latest_reading": None,
                "classification": {
                    "status": "unknown",
                    "color": "gray",
                    "alert": False,
                }
            })

    conn.close()
    return {"locations": result}


@app.get("/api/data/{location_id}")
async def get_location_data(location_id: int):
    """
    Get detailed water quality data for a specific location.
    Includes: location info, all historical readings, classification, and insights.
    """
    conn = get_connection()
    cursor = conn.cursor()

    # Get location info
    cursor.execute("SELECT * FROM locations WHERE id = ?", (location_id,))
    location = cursor.fetchone()
    if not location:
        conn.close()
        raise HTTPException(status_code=404, detail="Location not found")

    location = dict(location)

    # Get all readings for this location (ordered by time)
    cursor.execute("""
        SELECT pH, turbidity, dissolved_oxygen, timestamp
        FROM water_data
        WHERE location_id = ?
        ORDER BY timestamp ASC
    """, (location_id,))
    readings = [dict(row) for row in cursor.fetchall()]

    # Classify the latest reading
    latest = readings[-1] if readings else None
    classification = None
    if latest:
        classification = classify_water(
            latest["pH"], latest["turbidity"], latest["dissolved_oxygen"]
        )

    # Calculate trends
    trends = _calculate_trends(readings) if len(readings) >= 2 else None

    conn.close()

    return {
        "location": location,
        "readings": readings,
        "latest_reading": latest,
        "classification": classification,
        "trends": trends,
        "reading_count": len(readings),
    }


@app.post("/api/refresh")
async def refresh_data():
    """
    Simulate a data refresh by adding new readings with slight variations.
    This mimics periodic sensor updates.
    """
    conn = get_connection()
    cursor = conn.cursor()

    now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    # Get all locations
    cursor.execute("SELECT id FROM locations")
    location_ids = [row["id"] for row in cursor.fetchall()]

    new_readings = []
    for loc_id in location_ids:
        # Get the latest reading for this location
        cursor.execute("""
            SELECT pH, turbidity, dissolved_oxygen
            FROM water_data
            WHERE location_id = ?
            ORDER BY timestamp DESC
            LIMIT 1
        """, (loc_id,))
        latest = cursor.fetchone()

        if latest:
            latest = dict(latest)
            # Add small random variations (simulating sensor drift)
            new_pH = max(2.0, min(12.0, latest["pH"] + random.uniform(-0.3, 0.3)))
            new_turbidity = max(0, latest["turbidity"] + random.uniform(-5, 5))
            new_do = max(0, min(14.0, latest["dissolved_oxygen"] + random.uniform(-0.5, 0.5)))

            cursor.execute("""
                INSERT INTO water_data (location_id, pH, turbidity, dissolved_oxygen, timestamp)
                VALUES (?, ?, ?, ?, ?)
            """, (loc_id, round(new_pH, 1), round(new_turbidity, 1),
                  round(new_do, 1), now))

            classification = classify_water(new_pH, new_turbidity, new_do)
            new_readings.append({
                "location_id": loc_id,
                "pH": round(new_pH, 1),
                "turbidity": round(new_turbidity, 1),
                "dissolved_oxygen": round(new_do, 1),
                "timestamp": now,
                "status": classification["status"],
            })

    conn.commit()
    conn.close()

    return {
        "message": "Data refreshed successfully",
        "timestamp": now,
        "readings_added": len(new_readings),
        "new_readings": new_readings,
    }


@app.get("/api/stats")
async def get_stats():
    """Get overall statistics for the dashboard header."""
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("SELECT COUNT(*) as count FROM locations")
    total_locations = cursor.fetchone()["count"]

    # Get latest reading per location and classify
    safe_count = 0
    moderate_count = 0
    unsafe_count = 0

    cursor.execute("SELECT id FROM locations")
    for loc in cursor.fetchall():
        cursor.execute("""
            SELECT pH, turbidity, dissolved_oxygen
            FROM water_data
            WHERE location_id = ?
            ORDER BY timestamp DESC
            LIMIT 1
        """, (loc["id"],))
        latest = cursor.fetchone()
        if latest:
            classification = classify_water(
                latest["pH"], latest["turbidity"], latest["dissolved_oxygen"]
            )
            if classification["status"] == "safe":
                safe_count += 1
            elif classification["status"] == "moderate":
                moderate_count += 1
            else:
                unsafe_count += 1

    cursor.execute("SELECT COUNT(*) as count FROM water_data")
    total_readings = cursor.fetchone()["count"]

    cursor.execute("SELECT MAX(timestamp) as latest FROM water_data")
    latest_update = cursor.fetchone()["latest"]

    conn.close()

    return {
        "total_locations": total_locations,
        "safe_count": safe_count,
        "moderate_count": moderate_count,
        "unsafe_count": unsafe_count,
        "total_readings": total_readings,
        "latest_update": latest_update,
    }


def _calculate_trends(readings: list) -> dict:
    """Calculate trend direction for each parameter."""
    if len(readings) < 2:
        return None

    recent = readings[-1]
    previous = readings[-2]

    def trend(current, prev):
        diff = current - prev
        if abs(diff) < 0.1:
            return "stable"
        return "increasing" if diff > 0 else "decreasing"

    return {
        "pH": {
            "direction": trend(recent["pH"], previous["pH"]),
            "change": round(recent["pH"] - previous["pH"], 2),
        },
        "turbidity": {
            "direction": trend(recent["turbidity"], previous["turbidity"]),
            "change": round(recent["turbidity"] - previous["turbidity"], 2),
        },
        "dissolved_oxygen": {
            "direction": trend(recent["dissolved_oxygen"], previous["dissolved_oxygen"]),
            "change": round(recent["dissolved_oxygen"] - previous["dissolved_oxygen"], 2),
        },
    }


if __name__ == "__main__":
    import uvicorn
    uvicorn.run("main:app", host="0.0.0.0", port=8000, reload=True)
