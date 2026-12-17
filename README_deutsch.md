
# Daten des *Sigma ROX 11.1 Evo* Fahrradcomputers auslesen

Der *Sigma ROX 11.1 Evo* ist mein vielseitiger Begleiter auf dem Rennrad. Mit den GPS Daten liefert er Track, Geschwindigkeit und speichert auch die Herzfrequenz sofern ein Sensor über *ANT+* verbunden ist. Ich verwende einen handelüblichen Brustgurt, was problemlos funktioniert. Die Daten können auf dem Smartphone in der [SIGMA RIDE App](https://sigma.bike/de/product/ride-app//)   angesehen werden. Mit ein paar Zeilen [Python](https://www.python.org/) Code lassen sie sich auch nach Wunsch weiterverarbeiten.

<img src="img/ROX_11_1_Evo.jpg" alt="drawing" width="40%"/>

Dazu schließt man den Fahrradcomputer mit einem USB Kabel an den Rechner an. Man findet dort dann folgende Dateistruktur vor:

<img src="img/ROX_11_1Evo_Dateistruktur.png" alt="drawing" width="60%"/>

In dem Unterverzeichnis *Activities_synced* von *Activities* liegen die Daten der Trainingsessions als *.fit* Files vor. Die zu prozessierenden *.fit* Files kopiert man in das Verzeichnis /fit auf dem Desktop, wo man folgende Verzeichnisstruktur anlegen sollte:

<img src="img/PC_Verzeichnis_ROX11_1.png" alt="drawing" width="60%"/>

Die Python Files sollten sodann selbst-erklärend sein. um die Skripte auszuführen benötigt man eine Python Umgebung mit den entsprechenden Paketen. Die Skripte wurden unter Linux mit Hilfe von Claude-AI geschrieben.
