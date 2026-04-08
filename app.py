import streamlit as st
import pandas as pd
import sqlite3
import os
import matplotlib.pyplot as plt

# -------------------------------
# CONFIG
# -------------------------------
st.set_page_config(page_title="INCOIS Dashboard", layout="wide")
st.title("🌊 INCOIS Wind Dashboard")

DB_FILE = "sensor.db"
DATA_FOLDER = "data"

os.makedirs(DATA_FOLDER, exist_ok=True)

# -------------------------------
# DATABASE SETUP
# -------------------------------
conn = sqlite3.connect(DB_FILE, check_same_thread=False)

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

# -------------------------------
# 📤 FILE UPLOAD SECTION
# -------------------------------
st.subheader("📤 Upload Sensor Data")
st.caption("Format: Date, Time, WindSpeed, WindDirection, Pressure")

uploaded_file = st.file_uploader(
    "Upload .txt or .csv file",
    type=["txt", "csv"]
)

if uploaded_file is not None:
    try:
        df_upload = pd.read_csv(uploaded_file, header=None)
        df_upload.columns = ["Date","Time","WindSpeed","WindDirection","Pressure"]

        st.write("Preview:")
        st.dataframe(df_upload.head())

        inserted = 0

        for _, row in df_upload.iterrows():
            try:
                data = (
                    row["Date"],
                    row["Time"],
                    float(row["WindSpeed"]),
                    float(row["WindDirection"]),
                    float(row["Pressure"])
                )

                # Insert into DB
                conn.execute(
                    "INSERT OR IGNORE INTO sensor VALUES (?, ?, ?, ?, ?)",
                    data
                )

                # Save CSV (date-wise)
                date = row["Date"]
                file_path = os.path.join(DATA_FOLDER, f"{date}.csv")

                df_row = pd.DataFrame([data], columns=[
                    "Date","Time","WindSpeed","WindDirection","Pressure"
                ])

                if not os.path.exists(file_path):
                    df_row.to_csv(file_path, index=False)
                else:
                    df_row.to_csv(file_path, mode='a', header=False, index=False)

                inserted += 1

            except:
                continue

        conn.commit()

        st.success(f"✅ Uploaded successfully! {inserted} rows processed")

    except Exception as e:
        st.error(f"❌ Error: {e}")

# -------------------------------
# LOAD DATA FROM DB
# -------------------------------
df = pd.read_sql("SELECT * FROM sensor", conn)

if df.empty:
    st.warning("⚠️ No data available yet. Upload a file first.")
    st.stop()

# -------------------------------
# FILTER SECTION
# -------------------------------
st.subheader("📊 Data Visualization")

col1, col2 = st.columns(2)

with col1:
    selected_date = st.selectbox("📅 Select Date", sorted(df["Date"].unique()))

with col2:
    selected_param = st.selectbox(
        "📈 Select Parameter",
        ["WindSpeed", "WindDirection", "Pressure"]
    )

# -------------------------------
# FILTER DATA
# -------------------------------
filtered = df[df["Date"] == selected_date].copy()

filtered["DateTime"] = pd.to_datetime(filtered["Date"] + " " + filtered["Time"])

# -------------------------------
# 10-MINUTE AGGREGATION
# -------------------------------
filtered.set_index("DateTime", inplace=True)

resampled = filtered.resample("10min").mean(numeric_only=True)
resampled = resampled.dropna()

# -------------------------------
# GRAPH
# -------------------------------
st.subheader(f"{selected_param} (10-min interval)")

plt.figure()
plt.plot(resampled.index, resampled[selected_param], marker='o')
plt.xticks(rotation=45)
plt.xlabel("Time")
plt.ylabel(selected_param)
plt.tight_layout()

st.pyplot(plt)

# -------------------------------
# RAW DATA TABLE
# -------------------------------
st.subheader("📋 Raw Data")
st.dataframe(filtered.reset_index(), use_container_width=True)

# -------------------------------
# DOWNLOAD OPTIONS
# -------------------------------
st.subheader("⬇️ Download")

st.download_button(
    "Download Full Dataset",
    df.to_csv(index=False),
    "sensor_data.csv"
)

files = os.listdir(DATA_FOLDER)

if files:
    selected_file = st.selectbox("Download Date-wise File", files)
    with open(os.path.join(DATA_FOLDER, selected_file), "rb") as f:
        st.download_button("Download Selected File", f, selected_file)