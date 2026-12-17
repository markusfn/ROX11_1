'''
You can use the following Python script with fitparse (pip install fitparse) to export your SIGMA ROX 11.1 EVO .fit activity file into two separate CSVs: one for GPS & heart rate time-series (track_records.csv) and one for lap summaries (lap_summaries.csv).

Setup

Install the maintained fork of fitparse if you haven't already:
bash
pip install python-fitparse
'''
import csv
from pathlib import Path
from fitparse import FitFile

# Replace with the path to your mounted ROX 11.1 EVO .fit file
FIT_PATH = Path("/path/to/mounted/rox/activity.fit")
OUTPUT_DIR = Path("./output")
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)


def semicircles_to_degrees(semicircles):
  if semicircles is None:
    return None
  return semicircles * (180.0 / 2**31)


fitfile = FitFile(str(FIT_PATH))

# 1. Extract GPS tracks & heart rate (from 'record' messages)
records = []
for msg in fitfile.get_messages("record"):
  data = {field.name: field.value for field in msg}
  records.append({
      "timestamp": data.get("timestamp"),
      "latitude": semicircles_to_degrees(data.get("position_lat")),
      "longitude": semicircles_to_degrees(data.get("position_long")),
      "altitude_m": data.get("enhanced_altitude") or data.get("altitude"),
      "heart_rate_bpm": data.get("heart_rate"),
      "speed_ms": data.get("enhanced_speed") or data.get("speed"),
      "distance_m": data.get("distance"),
  })

# 2. Extract lap summaries (from 'lap' messages)
laps = []
for idx, msg in enumerate(fitfile.get_messages("lap"), start=1):
  data = {field.name: field.value for field in msg}
  laps.append({
      "lap_number": idx,
      "start_time": data.get("start_time"),
      "timestamp": data.get("timestamp"),
      "total_elapsed_time_s": data.get("total_elapsed_time"),
      "total_timer_time_s": data.get("total_timer_time"),
      "total_distance_m": data.get("total_distance"),
      "avg_heart_rate_bpm": data.get("avg_heart_rate"),
      "max_heart_rate_bpm": data.get("max_heart_rate"),
      "avg_speed_ms": data.get("enhanced_avg_speed") or data.get("avg_speed"),
      "max_speed_ms": data.get("enhanced_max_speed") or data.get("max_speed"),
      "total_ascent_m": data.get("total_ascent"),
      "total_descent_m": data.get("total_descent"),
  })


def write_csv(filepath, rows):
  if not rows:
    print(f"No data found for {filepath.name}")
    return
  with open(filepath, "w", newline="", encoding="utf-8") as f:
    writer = csv.DictWriter(f, fieldnames=rows[0].keys())
    writer.writeheader()
    writer.writerows(rows)
  print(f"Saved {len(rows)} rows to {filepath}")


write_csv(OUTPUT_DIR / f"{FIT_PATH.stem}_track.csv", records)
write_csv(OUTPUT_DIR / f"{FIT_PATH.stem}_laps.csv", laps)
