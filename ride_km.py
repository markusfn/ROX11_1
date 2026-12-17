#!/usr/bin/env python3
"""
ride_km.py - Total kilometres of all rides in a date interval (from .fit files).

Installation (once):
    pip install fitdecode

Usage (dates inclusive, format 2026-08-01 or 01.08.2026):
    python3 ride_km.py 2026-01-01 2026-12-31
    python3 ride_km.py 01.08.2026 31.08.2026 --list     # also list each ride
    python3 ride_km.py 2026-01-01 2026-12-31 -d /path/to/fit

By default the .fit files are read from the folder 'fit' next to this script.
"""

import argparse
import datetime as dt
import sys
from pathlib import Path
from zoneinfo import ZoneInfo

import fitdecode

LOCAL_TZ = ZoneInfo("Europe/Berlin")
BASE = Path(__file__).resolve().parent


def parse_date(text):
    for fmt in ("%Y-%m-%d", "%d.%m.%Y"):
        try:
            return dt.datetime.strptime(text, fmt).date()
        except ValueError:
            pass
    raise argparse.ArgumentTypeError(f"invalid date '{text}' (use 2026-08-01 or 01.08.2026)")


def ride_info(path):
    """Return (local start datetime, distance in km) of a .fit file."""
    start = None
    session_m = 0.0
    has_session = False
    last_record_m = 0.0
    first_record_time = None

    with fitdecode.FitReader(str(path)) as fit:
        for frame in fit:
            if not isinstance(frame, fitdecode.FitDataMessage):
                continue
            if frame.name == "session":
                has_session = True
                d = frame.get_value("total_distance", fallback=None)
                session_m += d or 0.0          # several sessions are possible
                s = frame.get_value("start_time", fallback=None)
                if s and (start is None or s < start):
                    start = s
            elif frame.name == "record":
                t = frame.get_value("timestamp", fallback=None)
                if first_record_time is None and t:
                    first_record_time = t
                d = frame.get_value("distance", fallback=None)
                if d is not None:
                    last_record_m = max(last_record_m, d)

    # fallback if the file has no summary (e.g. recording aborted)
    km = (session_m if has_session else last_record_m) / 1000
    start = start or first_record_time
    if start is None:
        return None, km
    if start.tzinfo is None:
        start = start.replace(tzinfo=dt.timezone.utc)
    return start.astimezone(LOCAL_TZ), km


def main():
    ap = argparse.ArgumentParser(description="Total km of all rides between two dates (inclusive)")
    ap.add_argument("start", type=parse_date, help="start date, e.g. 2026-01-01 or 01.01.2026")
    ap.add_argument("end", type=parse_date, help="end date (inclusive)")
    ap.add_argument("-d", "--dir", default=str(BASE / "fit"), help="folder with .fit files (default: fit/)")
    ap.add_argument("--list", action="store_true", help="also list each ride")
    args = ap.parse_args()

    if args.end < args.start:
        args.start, args.end = args.end, args.start

    folder = Path(args.dir)
    files = sorted(p for p in folder.iterdir() if p.is_file() and p.suffix.lower() == ".fit") \
        if folder.is_dir() else []
    if not files:
        sys.exit(f"No .fit files found in {folder}")

    rides, errors = [], []
    for p in files:
        try:
            start, km = ride_info(p)
        except Exception as e:
            errors.append(f"{p.name}: {e}")
            continue
        if start and args.start <= start.date() <= args.end:
            rides.append((start, km, p.name))

    rides.sort()
    total = sum(km for _, km, _ in rides)

    if args.list and rides:
        for start, km, name in rides:
            print(f"{start:%d.%m.%Y %H:%M}  {km:8.2f} km   {name}")
        print("-" * 40)

    print(f"Period:  {args.start:%d.%m.%Y} - {args.end:%d.%m.%Y}")
    print(f"Rides:   {len(rides)}")
    print(f"Total:   {total:.1f} km")
    if errors:
        print(f"\n{len(errors)} file(s) could not be read:")
        for e in errors:
            print("  " + e)


if __name__ == "__main__":
    main()
