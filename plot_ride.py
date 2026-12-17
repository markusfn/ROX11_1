#!/usr/bin/env python3
"""
plot_ride.py - Plot speed, altitude and heart rate of a ride (fit2csv.py CSV or any GPX file).

Installation (once):
    pip install pandas matplotlib

Folder layout (default):
    ROX11_1/
        fit2csv.py
        plot_ride.py
        fit/    <- .fit files
        csv/    <- *_records.csv from fit2csv.py
        plots/  <- PNG images are written here (created if needed)

Usage:
    python3 plot_ride.py                        # newest ride, x-axis = time, opens a window
    python3 plot_ride.py --x distance           # x-axis = distance in km
    python3 plot_ride.py --x moving             # x-axis = riding time, pauses cut out
    python3 plot_ride.py csv/<name>_records.csv # a specific ride
    python3 plot_ride.py csv/<name>.gpx         # a GPX file (also from Garmin, Strava, Komoot ...)
    python3 plot_ride.py --all                  # PNGs for all rides (no window)
    python3 plot_ride.py --smooth 10            # smooth speed/heart rate over 10 s

Works with both CSV formats of fit2csv.py (German ';' + ',' and --international ',' + '.').
"""

import argparse
import sys
from pathlib import Path

import matplotlib
import pandas as pd

BASE = Path(__file__).resolve().parent
GAP_SECONDS = 30  # longer recording gaps (pauses) are not connected by a line


def read_gpx(path):
    """Read a GPX track (from fit2csv.py, Garmin, Strava, Komoot ...).

    Reads position, elevation, time and - if present - heart rate, cadence,
    temperature and power from the track point extensions. GPX has no speed or
    distance, so both are calculated from the GPS positions.
    """
    import math
    import xml.etree.ElementTree as ET

    def local(tag):  # tag name without XML namespace
        return tag.rsplit("}", 1)[-1]

    ext_map = {"hr": "heart_rate_bpm", "heartrate": "heart_rate_bpm",
               "cad": "cadence_rpm", "cadence": "cadence_rpm",
               "atemp": "temperature_c", "temp": "temperature_c",
               "power": "power_w", "watts": "power_w"}
    rows = []
    for pt in ET.parse(path).getroot().iter():
        if local(pt.tag) != "trkpt":
            continue
        row = {"lat_deg": float(pt.get("lat")), "lon_deg": float(pt.get("lon"))}
        for el in pt.iter():
            name = local(el.tag)
            text = (el.text or "").strip()
            if not text:
                continue
            if name == "ele":
                row["altitude_m"] = float(text)
            elif name == "time":
                row["timestamp"] = text
            elif name.lower() in ext_map:
                row[ext_map[name.lower()]] = float(text)
        if "timestamp" in row:
            rows.append(row)
    if not rows:
        raise ValueError("no track points with time found")

    df = pd.DataFrame(rows)
    # GPX time is UTC -> local time, like in the CSV files
    df["timestamp"] = (pd.to_datetime(df["timestamp"], utc=True)
                       .dt.tz_convert("Europe/Berlin").dt.tz_localize(None))
    df = df.sort_values("timestamp").reset_index(drop=True)

    # distance between points (haversine) -> cumulative distance and speed
    lat, lon = df["lat_deg"].map(math.radians), df["lon_deg"].map(math.radians)
    dlat, dlon = lat.diff(), lon.diff()
    a = (dlat / 2).map(math.sin) ** 2 + lat.shift().map(math.cos) * lat.map(math.cos) * (dlon / 2).map(math.sin) ** 2
    step_m = (2 * 6371000 * a.map(lambda v: math.asin(math.sqrt(v)) if v == v else 0.0)).fillna(0)
    df["distance_km"] = step_m.cumsum() / 1000
    dt_s = df["timestamp"].diff().dt.total_seconds()
    speed = (step_m / dt_s * 3.6).where((dt_s > 0) & (dt_s <= GAP_SECONDS))
    # GPS speed is noisy -> 5-point rolling median
    df["speed_kmh"] = speed.rolling(5, center=True, min_periods=1).median()
    return df


def read_records(path):
    """Read a *_records.csv (or a .gpx file), detecting the format automatically."""
    if Path(path).suffix.lower() == ".gpx":
        return read_gpx(path)
    with open(path, encoding="utf-8-sig") as f:
        header = f.readline()
    if ";" in header:
        df = pd.read_csv(path, sep=";", decimal=",", encoding="utf-8-sig")
    else:
        df = pd.read_csv(path, sep=",", decimal=".", encoding="utf-8-sig")
    df["timestamp"] = pd.to_datetime(df["timestamp"])
    return df.sort_values("timestamp").reset_index(drop=True)


def break_gaps(df, cols):
    """Set values to NaN at the first point after a pause, so the line is interrupted."""
    gap = df["timestamp"].diff().dt.total_seconds() > GAP_SECONDS
    df.loc[gap, cols] = float("nan")
    return df


def summary(df):
    parts = []
    if "distance_km" in df:
        parts.append(f"{df['distance_km'].max():.1f} km")
    if "speed_kmh" in df:
        moving = df.loc[df["speed_kmh"] > 2, "speed_kmh"]
        if len(moving):
            parts.append(f"avg {moving.mean():.1f} km/h (moving), max {df['speed_kmh'].max():.1f} km/h")
    if "altitude_m" in df:
        parts.append(f"altitude {df['altitude_m'].min():.0f}-{df['altitude_m'].max():.0f} m")
    if "heart_rate_bpm" in df and df["heart_rate_bpm"].notna().any():
        hr = df["heart_rate_bpm"]
        parts.append(f"HR avg {hr.mean():.0f}, max {hr.max():.0f} bpm")
    return " | ".join(parts)


def plot_ride(path, x_axis="time", smooth=0, show=True, out_dir=None):
    import matplotlib.dates as mdates
    import matplotlib.pyplot as plt

    df = read_records(path)

    panels = [  # (column, label, colour)
        ("speed_kmh", "Speed [km/h]", "tab:blue"),
        ("altitude_m", "Altitude [m]", "tab:green"),
        ("heart_rate_bpm", "Heart rate [bpm]", "tab:red"),
    ]
    panels = [p for p in panels if p[0] in df.columns]
    if not panels:
        print(f"{path.name}: no speed/altitude/heart-rate columns found")
        return

    if smooth > 1:
        for col in ("speed_kmh", "heart_rate_bpm"):
            if col in df:
                df[col] = df[col].rolling(smooth, center=True, min_periods=1).mean()

    pause_x = []
    if x_axis == "distance" and "distance_km" in df:
        x, xlabel = df["distance_km"], "Distance [km]"
    elif x_axis == "moving":
        # riding time in minutes: pauses longer than GAP_SECONDS are cut out
        dt_s = df["timestamp"].diff().dt.total_seconds().fillna(0)
        is_gap = dt_s > GAP_SECONDS
        x = dt_s.where(~is_gap, 1).cumsum() / 60
        pause_x = list(x[is_gap])
        df = break_gaps(df, [p[0] for p in panels])
        xlabel = "Riding time [min] (pauses removed, dashed line = pause)"
    else:
        x_axis = "time"
        df = break_gaps(df, [p[0] for p in panels])
        x, xlabel = df["timestamp"], "Time"

    fig, axes = plt.subplots(len(panels), 1, sharex=True,
                             figsize=(12, 2.8 * len(panels)), constrained_layout=True)
    if len(panels) == 1:
        axes = [axes]

    name = path.name.replace("_records.csv", "").removesuffix(".gpx").removesuffix(".GPX")
    fig.suptitle(f"Ride {df['timestamp'].iloc[0]:%d.%m.%Y %H:%M}   ({summary(df)})", fontsize=11)

    for ax, (col, label, colour) in zip(axes, panels):
        y = df[col]
        if y.notna().any():
            ax.plot(x, y, color=colour, linewidth=0.9)
            if col == "altitude_m":
                ax.fill_between(x, y, y.min() - 5, color=colour, alpha=0.15)
                ax.set_ylim(bottom=y.min() - 5)
        else:
            ax.text(0.5, 0.5, "no data recorded (sensor not connected)",
                    transform=ax.transAxes, ha="center", va="center", color="grey")
        for px in pause_x:
            ax.axvline(px, color="grey", linestyle="--", linewidth=0.8)
        ax.set_ylabel(label)
        ax.grid(True, alpha=0.3)

    axes[-1].set_xlabel(xlabel)
    if x_axis == "time":
        axes[-1].xaxis.set_major_formatter(mdates.DateFormatter("%H:%M"))

    out_dir = Path(out_dir or BASE / "plots")
    out_dir.mkdir(parents=True, exist_ok=True)
    out = out_dir / f"{name}_{x_axis}.png"
    fig.savefig(out, dpi=120)
    print(f"saved: {out}")

    if show:
        plt.show()
    plt.close(fig)


def main():
    ap = argparse.ArgumentParser(description="Plot speed, altitude, heart rate of a ride")
    ap.add_argument("files", nargs="*", help="*_records.csv or .gpx file(s); default: newest *_records.csv in csv/")
    ap.add_argument("--x", choices=["time", "distance", "moving"], default="time",
                    help="x-axis: clock time, distance [km] or moving = riding time without pauses (default: time)")
    ap.add_argument("--all", action="store_true", help="plot all rides in csv/ (saves PNGs, no window)")
    ap.add_argument("--smooth", type=int, default=0, help="moving average over N seconds for speed/HR")
    ap.add_argument("--no-show", action="store_true", help="only save the PNG, do not open a window")
    ap.add_argument("-o", "--out", help="output folder for PNGs (default: plots/ next to the script)")
    args = ap.parse_args()

    if args.files:
        files = [Path(f) for f in args.files]
    else:
        files = sorted((BASE / "csv").glob("*_records.csv"), key=lambda p: p.stat().st_mtime)
        if not files:
            sys.exit(f"No *_records.csv found in {BASE / 'csv'} - run fit2csv.py first.")
        if not args.all:
            files = [max(files, key=lambda p: p.name)]  # file names start with the date

    show = not (args.all or args.no_show)
    if not show:
        matplotlib.use("Agg")  # no window needed

    for f in files:
        try:
            plot_ride(f, args.x, args.smooth, show, args.out)
        except Exception as e:
            print(f"{f.name}: ERROR {e}")


if __name__ == "__main__":
    main()
