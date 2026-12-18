# Stimmstöcke ohne Fusion fräsen – `stimmstock_cam.py` (18.12.2026)

Das Skript erzeugt aus der Fräsversion eines Stimmstocks (`Stimmstock_<reihe>_<ton>_fraesen.step` und `.dxf` aus `diskant.py`) die Mach3-Dateien für Vorder- und Rückseite, getrennt, eine Datei je Seite. Die Taschen kommen aus der DXF: Layer `Kanzelle_Tiefe_…` und `Abstufung_Tiefe_…`. Damit laufen die Kammern bis zur Sohlenlinie, auch durch die Keilverlängerung, und die Abstufungen bis über den Rand.

Aufruf: `python3 stimmstock_cam.py Stimmstock_1.reihe_B_fraesen.step <Ausgabeordner>`

Fräsweise nach Johanns CamBam-Begleiterstimmstöcken:
- jede Seite auf einem eigenen Brett, Innenseite oben, Holz 10 mm
- Koordinaten wie die aufgeklappte Zeichnung: Nullpunkt rechts, Y0 in der Mitte auf der Sohlenlinie, Z0 Oberkante; Vorderseite in +Y, Rückseite in −Y
- zuerst die Abstufungen (Oberflächen) über die ganze Seite, dann Kammer für Kammer von rechts nach links, jede ganz bis zu ihrem Boden
- je Tasche zuerst ein Innenprofil 2 mm unter ihrer Oberfläche mit F600, dann die Tasche von innen nach außen mit 40 % seitlicher Zustellung, Tiefenzustellung 2,5 mm, F1500, Eintauchen F300, gegenläufig
- der Außenrand wird nicht gefräst; außerhalb der Taschen wird nirgends gefräst, die Kammern bleiben zur Sohle hin geschlossen
- Fräser T0, Schaftfräser 2,5 mm

Noch nicht enthalten: schräge Kammerböden. Das Modell hat derzeit keine; dafür braucht jede Kammer zuerst eine Tiefe oben und eine an der Sohle in `diskant.py`.

Kontrolle in CAMotics: `Stimmstock_1_Vorderseite.camotics` bzw. `Stimmstock_1_Rueckseite.camotics` öffnen. Zur Ansicht in Fusion legt der Modus `nc_ansicht` in `POM_Fraesen` die Bahnen als Skizzen über das Modell; `nc_ansicht.txt` in `Register_POM` nennt in Zeile 1 die STEP-Datei und in Zeile 2 die Bahnen-Datei (`…_ansicht.json`).
