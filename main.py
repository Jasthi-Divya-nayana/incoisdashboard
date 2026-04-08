from fastapi import FastAPI
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles
import sqlite3
import threading
import time
import os
from datetime import datetime
import pandas as pd

app = FastAPI()

# -----------------------------
# BASE PATH (IMPORTANT FIX)
# -----------------------------
BASE_DIR = os.path.dirname(os.path.abspath(__file__))

# -----------------------------
# STATIC FILES
# -----------------------------
app.mount("/static", StaticFiles(directory=os.path.join(BASE_DIR, "static")), name="static")

# -----------------------------
# DATABASE
# -----------------------------
db_path = os.path.join(BASE_DIR, "sensor.db")
conn = sqlite3.connect(db_path, check_same_thread=False)

conn.execute("""
CREATE TABLE IF NOT EXISTS sensor (
    Date TEXT,
    Time TEXT,
    WindSpeed REAL,
    WindDirection REAL,
    Pressure REAL,
    UNIQUE(Date, Time)
)
""")

# -----------------------------
# DATA INGESTION
# -----------------------------
FILE_NAME = os.path.join(BASE_DIR, "sensor.txt")

def read_sensor():
    if not os.path.exists(FILE_NAME):
        return

    with open(FILE_NAME) as f:
        for line in f:
            line = line.strip()

            if not line:
                continue

            parts = line.split(",")

            if len(parts) != 5:
                continue

            try:
                conn.execute(
                    "INSERT OR IGNORE INTO sensor VALUES (?, ?, ?, ?, ?)",
                    (parts[0], parts[1], float(parts[2]), float(parts[3]), float(parts[4]))
                )
            except Exception as e:
                print("Insert error:", e)

    conn.commit()

# Load once
read_sensor()

# Background ingestion
def background_task():
    while True:
        read_sensor()
        time.sleep(5)

threading.Thread(target=background_task, daemon=True).start()

# -----------------------------
# FRONTEND (SAFE)
# -----------------------------
@app.get("/", response_class=HTMLResponse)
def home():
    try:
        html_path = os.path.join(BASE_DIR, "templates", "index.html")
        with open(html_path, "r", encoding="utf-8") as f:
            return f.read()
    except Exception as e:
        print("HTML ERROR:", e)
        return f"<h1>Error loading HTML</h1><p>{e}</p>"

# -----------------------------
# API (FULL SAFE VERSION)
# -----------------------------
@app.get("/data")
def get_data(start: str, end: str):
    try:
        print("Incoming:", start, end)

        try:
            start_date = datetime.strptime(start, "%d-%m-%Y").strftime("%Y-%m-%d")
            end_date = datetime.strptime(end, "%d-%m-%Y").strftime("%Y-%m-%d")
        except:
            start_date = start
            end_date = end

        cursor = conn.execute(
            "SELECT * FROM sensor WHERE Date BETWEEN ? AND ?",
            (start_date, end_date)
        )

        rows = cursor.fetchall()
        print("Rows fetched:", len(rows))

        if not rows:
            return []

        df = pd.DataFrame(rows, columns=[
            "Date", "Time", "WindSpeed", "WindDirection", "Pressure"
        ])

        # SAFE datetime
        df["DateTime"] = pd.to_datetime(
            df["Date"].astype(str) + " " + df["Time"].astype(str),
            errors="coerce"
        )

        df = df.dropna(subset=["DateTime"])

        if df.empty:
            return []

        df.set_index("DateTime", inplace=True)

        # 10-min averaging
        df = df.resample("10min").mean(numeric_only=True)

        df = df.dropna().reset_index()

        print("Processed rows:", len(df))

        return df.to_dict(orient="records")

    except Exception as e:
        print("🔥 ERROR:", e)
        return []