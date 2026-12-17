# Reading Data from the *Sigma ROX 11.1 Evo* Bike Computer

The *Sigma ROX 11.1 Evo* is my versatile companion on the road bike. Using GPS data, it provides the track and speed, and also records heart rate if a sensor is connected via *ANT+*. I use a standard chest strap, which works without any issues. The data can be viewed on a smartphone in the [SIGMA RIDE App](https://sigma.bike/de/product/ride-app//). With a few lines of [Python](https://www.python.org/) code, it can also be processed further as desired.

<img src="img/ROX_11_1_Evo.jpg" alt="drawing" width="40%"/>

To do this, connect the bike computer to the computer using a USB cable. You will then see the following file structure:

<img src="img/ROX_11_1Evo_Dateistruktur.png" alt="drawing" width="60%"/>

Inside the *Activities_synced* subdirectory of *Activities*, the data from training sessions is stored as *.fit* files. Copy the *.fit* files to be processed into the `/fit` directory on the Desktop, where you should create the following directory structure:

<img src="img/PC_Verzeichnis_ROX11_1.png" alt="drawing" width="60%"/>

The Python files should then be self-explanatory. To run the scripts, you need a Python environment with the appropriate packages installed. The scripts were written on Linux with the help of Claude AI.
```[cite: 1]
