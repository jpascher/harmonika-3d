# Klappen Reihen 1–3 – Register zwei (18.12.2026)

Die normale Klappe ist 29,5 × 30,1 mm groß. Ihre Kontur ist `Klappen-rand-aussen` aus `boden.dxf` (Block *U3), unverändert übernommen. Gebraucht werden 38 Stück, nämlich alle 50 Klappen ohne die 12 der inneren Reihe. Die Dateien enthalten 40 Stück, also 2 Reserve. Die innere Reihe hat eine eigene Form, siehe `../Klappen_innen/`.

- `Klappen_normal_Holz4_T24.nc`: Fräsdatei (Mach3) für die Klappen aus Holz 4 mm. Fräser 2,4 mm, Profil außen gegenläufig, F800, Eintauchen F300, Zustellung 2 mm, Endtiefe −5,0 (4 mm Holz + 1 mm in die Unterlage), keine Haltestege. Nullpunkt ist die Rohteilecke links vorne, Z0 die Oberkante des Holzes. Rohteil 241,0 × 176,7 mm. Jede Klappe wird ganz fertig gefräst, die von der Rohteilecke am weitesten entfernte zuerst.
- `Klappen_normal_Fraesen_Holz4.dxf`: dieselbe Lage als Zeichnung, mit den originalen Bögen (Layer `Kontur_aussen_Fraeser2,4`, `Rohteil`).
- `Klappen_normal_Laser_Filz.dxf`, `Klappen_normal_Laser_Leder.dxf`: Polster zum Laserschneiden, gleich groß wie die Klappe, 1,5 mm Abstand, Layer `Laser_schneiden`.
- `klappen_normal.py`: erzeugt die Dateien neu (`python3 klappen_normal.py <Ordner> <boden.dxf>`).
