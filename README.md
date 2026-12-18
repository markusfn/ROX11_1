# Reading Data from the *Sigma ROX 11.1 Evo* Bike Computer

The *Sigma ROX 11.1 Evo* is my versatile companion on the road bike. Using GPS data, it provides the track, speed, and elevation, and also records heart rate if a sensor is connected via *ANT+*. I use a standard chest strap (no-name), which works without any issues. The data can be viewed on a smartphone in the [SIGMA RIDE App](https://sigma.bike/de/product/ride-app//). Alternatively, it can be read out with a few lines of [Python](https://www.python.org/) code and processed further as desired.

<img src="img/ROX_11_1_Evo.jpg" alt="drawing" width="40%"/>

To do this, connect the bike computer to your computer using a USB cable. You will then find the following file structure:

<img src="img/ROX_11_1Evo_Dateistruktur.png" alt="drawing" width="60%"/>

Inside the *Activities_synced* subdirectory of *Activities*, the training session data is stored as *.fit* files. Copy the *.fit* files to be processed into the `/fit` directory on the desktop, where you should create the following folder structure:

<img src="img/PC_Verzeichnis_ROX11_1.png" alt="drawing" width="60%"/>

The Python files should then be self-explanatory. To run the scripts, you need a Python environment with the required packages. The scripts were written on Linux with the help of Claude AI.

<u>**fit2csv_1_file.py**</u> - Converts .fit files (e.g., Sigma ROX 11.1) into readable CSV files.

Installation (once):
    pip install fitdecode

Usage:
    python fit2csv_1_file.py ride.fit                  # a single file
    python fit2csv_1_file.py folder_with_fit_files/    # all .fit files in a folder
    python fit2csv_1_file.py ride.fit --international  # comma as separator, dot as decimal mark
    python fit2csv_1_file.py ride.fit --nur-gpx        # track only as GPX
    python fit2csv_1_file.py ride.fit --kein-gpx       # CSV files only

Generated per .fit file:
    <name>_records.csv  - data points (usually 1 per second): time, GPS, elevation, speed, heart rate, ...
    <name>_laps.csv     - laps
    <name>_session.csv  - ride summary
    <name>.gpx          - GPS track (with elevation, time, heart rate, cadence, temperature)

The default is the German Excel format (semicolon, decimal comma) so the
file opens cleanly in Excel with a double-click.

**<u>fit2csv.py</u>** - Converts .fit files (e.g., Sigma ROX 11.1) into readable CSV files.

Installation (once):
    pip install fitdecode

Folder layout (default, without arguments):
    ROX11_1/
        fit2csv.py
        fit/   <- place .fit files here
        csv/   <- CSV and GPX files end up here (created if needed)

Usage:
    python fit2csv.py                            # all new files from fit/ -> csv/
    python fit2csv.py --alle                     # reconvert all files
    python fit2csv.py ride.fit -o target_folder    # a specific file / different output folder
    python fit2csv.py ride.fit --international   # comma as separator, dot as decimal mark
    python fit2csv.py ride.fit --nur-gpx         # track only as GPX
    python fit2csv.py ride.fit --kein-gpx        # CSV files only

Generated per .fit file:
    <name>_records.csv  - data points (usually 1 per second): time, GPS, elevation, speed, heart rate, ...
    <name>_laps.csv     - laps
    <name>_session.csv  - ride summary
    <name>.gpx          - GPS track (with elevation, time, heart rate, cadence, temperature)

The default is the German Excel format (semicolon, decimal comma) so the
file opens cleanly in Excel with a double-click.

**<u>plot_ride.py</u>** - Plot speed, altitude and heart rate of a ride (fit2csv.py CSV or any GPX file).

The .fit files must be processed beforehand.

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