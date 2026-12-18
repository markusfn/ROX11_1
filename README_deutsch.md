
# Daten des *Sigma ROX 11.1 Evo* Fahrradcomputers auslesen

Der *Sigma ROX 11.1 Evo* ist mein vielseitiger Begleiter auf dem Rennrad. Mit den GPS Daten liefert er Track, Geschwindigkeit, Höhe und speichert auch die Herzfrequenz, sofern ein Sensor über *ANT+* verbunden ist. Ich verwende einen handelsüblichen Brustgurt (noname), was problemlos funktioniert. Die Daten können auf dem Smartphone in der [SIGMA RIDE App](https://sigma.bike/de/product/ride-app//)   angesehen werden. Alternativ lassen sie sich auch mit ein paar Zeilen [Python](https://www.python.org/) Code auslesen und nach Wunsch weiter prozessieren.

<img src="img/ROX_11_1_Evo.jpg" alt="drawing" width="40%"/>

Dazu schließt man den Fahrradcomputer mit einem USB Kabel an den Rechner an. Man findet dort dann folgende Dateistruktur vor:

<img src="img/ROX_11_1Evo_Dateistruktur.png" alt="drawing" width="60%"/>

In dem Unterverzeichnis *Activities_synced* von *Activities* liegen die Daten der Trainingsessions als *.fit* Files vor. Die zu prozessierenden *.fit* Files kopiert man in das Verzeichnis /fit auf dem Desktop, wo man folgende Verzeichnisstruktur anlegen sollte:

<img src="img/PC_Verzeichnis_ROX11_1.png" alt="drawing" width="60%"/>

Die Python Files sollten sodann selbst-erklärend sein. um die Skripte auszuführen benötigt man eine Python Umgebung mit den entsprechenden Paketen. Die Skripte wurden unter Linux mit Hilfe von Claude-AI geschrieben.

<u>**fit2csv_1_file.py**</u> - Wandelt .fit-Dateien (z. B. Sigma ROX 11.1) in lesbare CSV-Dateien um.

Installation (einmalig):
    pip install fitdecode

Aufruf:
    python fit2csv_1_file.py fahrt.fit                 # eine Datei
    python fit2csv_1_file.py ordner_mit_fit_dateien/   # alle .fit-Dateien eines Ordners
    python fit2csv_1_file.py fahrt.fit --international # Komma als Trenner, Punkt als Dezimalzeichen
    python fit2csv_1_file.py fahrt.fit --nur-gpx       # nur den Track als GPX
    python fit2csv_1_file.py fahrt.fit --kein-gpx      # nur die CSV-Dateien

Pro .fit-Datei entstehen:
    <name>_records.csv  - die Messpunkte (meist 1 pro Sekunde): Zeit, GPS, Höhe, Tempo, Puls, ...
    <name>_laps.csv     - die Runden/Laps
    <name>_session.csv  - die Zusammenfassung der Fahrt
    <name>.gpx          - der GPS-Track (mit Höhe, Zeit, Puls, Trittfrequenz, Temperatur)

Standard ist das deutsche Excel-Format (Semikolon, Dezimalkomma), damit sich die
Datei per Doppelklick sauber in Excel öffnet.

**<u>fit2csv.py</u>** - Wandelt .fit-Dateien (z. B. Sigma ROX 11.1) in lesbare CSV-Dateien um.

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

**<u>plot_ride.py</u>** - Plot speed, altitude and heart rate of a ride (fit2csv.py CSV or any GPX file).

Die .fit Files müssen vorher prozessiert werden.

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

**<u>ride_km.py</u>** - Total kilometres of all rides in a date interval (from .fit files).

Installation (once):
    pip install fitdecode

Usage (dates inclusive, format 2026-08-01 or 01.08.2026):
    python3 ride_km.py 2026-01-01 2026-12-31
    python3 ride_km.py 01.08.2026 31.08.2026 --list     # also list each ride
    python3 ride_km.py 2026-01-01 2026-12-31 -d /path/to/fit

By default the .fit files are read from the folder 'fit' next to this script.
