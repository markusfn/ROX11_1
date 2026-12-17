#!/usr/bin/env python3
"""
fit2csv.py - Wandelt .fit-Dateien (z. B. Sigma ROX 11.1) in lesbare CSV-Dateien um.

Installation (einmalig):
    pip install fitdecode

Ordnerstruktur (Standard, ohne Angaben):
    ROX11_1/
        fit2csv.py
        fit/   <- hier die .fit-Dateien ablegen
        csv/   <- hier landen CSV- und GPX-Dateien (wird bei Bedarf angelegt)

Aufruf:
    python fit2csv.py                           # alle neuen Dateien aus fit/ -> csv/
    python fit2csv.py --alle                    # alle Dateien neu umwandeln
    python fit2csv.py fahrt.fit -o zielordner   # eine bestimmte Datei / anderer Zielordner
    python fit2csv.py fahrt.fit --international # Komma als Trenner, Punkt als Dezimalzeichen
    python fit2csv.py fahrt.fit --nur-gpx       # nur den Track als GPX
    python fit2csv.py fahrt.fit --kein-gpx      # nur die CSV-Dateien

Pro .fit-Datei entstehen:
    <name>_records.csv  - die Messpunkte (meist 1 pro Sekunde): Zeit, GPS, Höhe, Tempo, Puls, ...
    <name>_laps.csv     - die Runden/Laps
    <name>_session.csv  - die Zusammenfassung der Fahrt
    <name>.gpx          - der GPS-Track (mit Höhe, Zeit, Puls, Trittfrequenz, Temperatur)

Standard ist das deutsche Excel-Format (Semikolon, Dezimalkomma), damit sich die
Datei per Doppelklick sauber in Excel öffnet.
"""

import argparse
import csv
import datetime as dt
import sys
from pathlib import Path
from zoneinfo import ZoneInfo

import fitdecode

LOCAL_TZ = ZoneInfo("Europe/Berlin")
SEMICIRCLE_TO_DEG = 180.0 / 2**31

# Felder, die schöner benannt / umgerechnet werden: name -> (neuer Name, Umrechnung)
CONVERSIONS = {
    "position_lat":        ("lat_deg",            lambda v: round(v * SEMICIRCLE_TO_DEG, 7)),
    "position_long":       ("lon_deg",            lambda v: round(v * SEMICIRCLE_TO_DEG, 7)),
    "start_position_lat":  ("start_lat_deg",      lambda v: round(v * SEMICIRCLE_TO_DEG, 7)),
    "start_position_long": ("start_lon_deg",      lambda v: round(v * SEMICIRCLE_TO_DEG, 7)),
    "end_position_lat":    ("end_lat_deg",        lambda v: round(v * SEMICIRCLE_TO_DEG, 7)),
    "end_position_long":   ("end_lon_deg",        lambda v: round(v * SEMICIRCLE_TO_DEG, 7)),
    "speed":               ("speed_kmh",          lambda v: round(v * 3.6, 2)),
    "avg_speed":           ("avg_speed_kmh",      lambda v: round(v * 3.6, 2)),
    "max_speed":           ("max_speed_kmh",      lambda v: round(v * 3.6, 2)),
    "distance":            ("distance_km",        lambda v: round(v / 1000, 4)),
    "total_distance":      ("total_distance_km",  lambda v: round(v / 1000, 4)),
    "altitude":            ("altitude_m",         None),
    "heart_rate":          ("heart_rate_bpm",     None),
    "cadence":             ("cadence_rpm",        None),
    "power":               ("power_w",            None),
    "temperature":         ("temperature_c",      None),
    "grade":               ("grade_percent",      None),
}

# "enhanced_*" sind bei Sigma Dubletten der normalen Felder -> weglassen
SKIP_PREFIXES = ("enhanced_", "unknown_")


def to_local(value):
    """Datum/Zeit in Ortszeit (Europe/Berlin) als lesbaren Text."""
    if isinstance(value, dt.datetime):
        if value.tzinfo is None:
            value = value.replace(tzinfo=dt.timezone.utc)
        return value.astimezone(LOCAL_TZ).strftime("%Y-%m-%d %H:%M:%S")
    return value


def clean_fields(frame):
    """Wandelt eine FIT-Nachricht in ein dict mit lesbaren Namen und Einheiten."""
    row = {}
    for field in frame.fields:
        name, value = field.name, field.value
        if value is None or name.startswith(SKIP_PREFIXES):
            continue
        if name in CONVERSIONS:
            new_name, func = CONVERSIONS[name]
            row[new_name] = func(value) if func else value
        elif isinstance(value, (tuple, list)):
            row[name] = "|".join(str(v) for v in value)
        else:
            row[name] = to_local(value)
    return row


def read_fit(path):
    messages = {"record": [], "lap": [], "session": [], "trackpoints": [], "sport": None}
    with fitdecode.FitReader(str(path)) as fit:
        for frame in fit:
            if not isinstance(frame, fitdecode.FitDataMessage):
                continue
            if frame.name in ("record", "lap", "session"):
                messages[frame.name].append(clean_fields(frame))
            if frame.name == "record":
                tp = track_point(frame)
                if tp:
                    messages["trackpoints"].append(tp)
            elif frame.name == "sport" and frame.has_field("name"):
                messages["sport"] = frame.get_value("name")
    return messages


# ---------------------------------------------------------------- GPX-Export

def _val(frame, *names):
    """Erstes vorhandenes Feld (z. B. enhanced_altitude, sonst altitude)."""
    for n in names:
        if frame.has_field(n):
            v = frame.get_value(n)
            if v is not None:
                return v
    return None


def track_point(frame):
    """Ein Trackpunkt mit Rohwerten (UTC-Zeit) für die GPX-Datei, oder None ohne GPS."""
    lat, lon = _val(frame, "position_lat"), _val(frame, "position_long")
    if lat is None or lon is None:
        return None
    return {
        "lat": lat * SEMICIRCLE_TO_DEG,
        "lon": lon * SEMICIRCLE_TO_DEG,
        "ele": _val(frame, "enhanced_altitude", "altitude"),
        "time": _val(frame, "timestamp"),
        "hr": _val(frame, "heart_rate"),
        "cad": _val(frame, "cadence"),
        "temp": _val(frame, "temperature"),
        "power": _val(frame, "power"),
    }


def write_gpx(points, out_path, name):
    from xml.sax.saxutils import escape

    lines = [
        '<?xml version="1.0" encoding="UTF-8"?>',
        '<gpx version="1.1" creator="fit2csv.py"',
        '     xmlns="http://www.topografix.com/GPX/1/1"',
        '     xmlns:gpxtpx="http://www.garmin.com/xmlschemas/TrackPointExtension/v1"',
        '     xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance"',
        '     xsi:schemaLocation="http://www.topografix.com/GPX/1/1 '
        'http://www.topografix.com/GPX/1/1/gpx.xsd">',
        f"  <trk>\n    <name>{escape(name)}</name>\n    <type>cycling</type>\n    <trkseg>",
    ]
    for p in points:
        lines.append(f'      <trkpt lat="{p["lat"]:.7f}" lon="{p["lon"]:.7f}">')
        if p["ele"] is not None:
            lines.append(f'        <ele>{p["ele"]:.1f}</ele>')
        if isinstance(p["time"], dt.datetime):
            t = p["time"]
            if t.tzinfo is None:
                t = t.replace(tzinfo=dt.timezone.utc)
            lines.append(f'        <time>{t.astimezone(dt.timezone.utc):%Y-%m-%dT%H:%M:%SZ}</time>')
        # Puls, Trittfrequenz, Temperatur im Garmin-Format (verstehen Strava, Komoot, GPXSee ...)
        ext = []
        if p["temp"] is not None:
            ext.append(f'<gpxtpx:atemp>{p["temp"]}</gpxtpx:atemp>')
        if p["hr"] is not None:
            ext.append(f'<gpxtpx:hr>{p["hr"]}</gpxtpx:hr>')
        if p["cad"] is not None:
            ext.append(f'<gpxtpx:cad>{p["cad"]}</gpxtpx:cad>')
        if ext:
            lines.append("        <extensions><gpxtpx:TrackPointExtension>"
                         + "".join(ext) + "</gpxtpx:TrackPointExtension></extensions>")
        if p["power"] is not None:  # Leistung: nicht standardisiert, Strava liest <power>
            if ext:
                lines[-1] = lines[-1].replace("<extensions>", f'<extensions><power>{p["power"]}</power>', 1)
            else:
                lines.append(f'        <extensions><power>{p["power"]}</power></extensions>')
        lines.append("      </trkpt>")
    lines.append("    </trkseg>\n  </trk>\n</gpx>\n")
    Path(out_path).write_text("\n".join(lines), encoding="utf-8")


def format_value(v, decimal_comma):
    if isinstance(v, float):
        v = repr(round(v, 7))  # Rundungsreste wie 481.20000000000005 entfernen
        return v.replace(".", ",") if decimal_comma else v
    return v


def write_csv(rows, out_path, delimiter, decimal_comma):
    if not rows:
        return False
    # Spaltenreihenfolge: in der Reihenfolge des ersten Auftretens, timestamp zuerst
    columns = []
    for r in rows:
        for k in r:
            if k not in columns:
                columns.append(k)
    if "timestamp" in columns:
        columns.remove("timestamp")
        columns.insert(0, "timestamp")

    # utf-8-sig, damit Excel Umlaute korrekt erkennt
    with open(out_path, "w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, fieldnames=columns, delimiter=delimiter, extrasaction="ignore")
        w.writeheader()
        for r in rows:
            w.writerow({k: format_value(v, decimal_comma) for k, v in r.items()})
    return True


def convert(path, out_dir, delimiter, decimal_comma, do_csv=True, do_gpx=True):
    msgs = read_fit(path)
    stem = out_dir / path.stem
    if do_csv:
        for kind, suffix in (("record", "records"), ("lap", "laps"), ("session", "session")):
            out = Path(f"{stem}_{suffix}.csv")
            if write_csv(msgs[kind], out, delimiter, decimal_comma):
                print(f"  {out.name}: {len(msgs[kind])} Zeilen")
    if do_gpx:
        if msgs["trackpoints"]:
            out = Path(f"{stem}.gpx")
            write_gpx(msgs["trackpoints"], out, msgs["sport"] or path.stem)
            print(f"  {out.name}: {len(msgs['trackpoints'])} Trackpunkte")
        else:
            print("  keine GPS-Daten -> keine GPX-Datei")


def is_up_to_date(path, out_dir):
    """True, wenn es zur .fit-Datei schon eine neuere records.csv oder .gpx gibt."""
    for cand in (out_dir / f"{path.stem}_records.csv", out_dir / f"{path.stem}.gpx"):
        if cand.exists() and cand.stat().st_mtime >= path.stat().st_mtime:
            return True
    return False


def main():
    base = Path(__file__).resolve().parent  # Ordner, in dem das Skript liegt
    ap = argparse.ArgumentParser(description="FIT -> CSV/GPX (Sigma ROX u. a.)")
    ap.add_argument("input", nargs="?", default=str(base / "fit"),
                    help="fit-Datei oder Ordner mit fit-Dateien (Standard: Unterordner 'fit' neben dem Skript)")
    ap.add_argument("-o", "--ausgabe", default=str(base / "csv"),
                    help="Zielordner (Standard: Unterordner 'csv' neben dem Skript)")
    ap.add_argument("--alle", action="store_true",
                    help="alle Dateien neu umwandeln, auch die schon umgewandelten")
    ap.add_argument("--international", action="store_true",
                    help="Komma als Trennzeichen und Punkt als Dezimalzeichen statt deutschem Excel-Format")
    group = ap.add_mutually_exclusive_group()
    group.add_argument("--nur-gpx", action="store_true", help="nur die GPX-Datei schreiben")
    group.add_argument("--kein-gpx", action="store_true", help="keine GPX-Datei schreiben")
    args = ap.parse_args()

    delimiter, decimal_comma = (",", False) if args.international else (";", True)

    src = Path(args.input)
    if src.is_dir():
        files = sorted(p for p in src.iterdir() if p.is_file() and p.suffix.lower() == ".fit")
    elif src.is_file():
        files = [src]
    else:
        sys.exit(f"Nicht gefunden: {src}")
    if not files:
        sys.exit(f"Keine .fit-Dateien in {src} gefunden.")

    out_dir = Path(args.ausgabe)
    out_dir.mkdir(parents=True, exist_ok=True)
    print(f"Quelle: {src}\nZiel:   {out_dir}\n")

    done = skipped = failed = 0
    for p in files:
        if not args.alle and is_up_to_date(p, out_dir):
            skipped += 1
            continue
        print(p.name)
        try:
            convert(p, out_dir, delimiter, decimal_comma,
                    do_csv=not args.nur_gpx, do_gpx=not args.kein_gpx)
            done += 1
        except Exception as e:  # defekte Datei soll den Rest nicht stoppen
            print(f"  FEHLER: {e}")
            failed += 1

    print(f"\nFertig: {done} umgewandelt, {skipped} schon vorhanden (uebersprungen), {failed} Fehler.")


if __name__ == "__main__":
    main()
