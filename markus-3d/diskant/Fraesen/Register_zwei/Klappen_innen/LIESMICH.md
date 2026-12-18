# Klappen innere Reihe – Register zwei (18.12.2026)

Die innere Klappenreihe bekommt eine eigene, kleinere Klappe (23,0 × 27,8 mm). Die Kontur ist die Hülle um die drei Bodenöffnungen 8 × 9,8 mm, 2,5 mm nach außen versetzt, alle Ecken R 2,5. Mit der bisherigen Klappe (29,5 × 30,1) blieben beim Öffnen der innersten Reihe nur 1,0 mm zur Nachbarklappe, mit der neuen sind es 3,4 mm. Die übrigen Reihen behalten die bisherige Klappe.

Gebraucht werden 12 Stück: 11 für die Hebelreihe 4 und die Des-Klappe am Ende der Reihe, die vom Hebel der äußeren Knopfreihe betätigt wird. Die Dateien enthalten 14 Stück, also 2 Reserve.

- `Klappe_innere_Reihe_Register_zwei.dxf` / `.png`: Einzelzeichnung mit Maßen; der Nullpunkt ist die Mitte der Öffnungsgruppe.
- `Klappen_innen_Holz4_T24.nc`: Fräsdatei (Mach3) für die Klappen aus Holz 4 mm. Fräser 2,4 mm, Profil außen gegenläufig, F800, Eintauchen F300, Zustellung 2 mm, Endtiefe −5,0 (4 mm Holz + 1 mm in die Unterlage), keine Haltestege. Nullpunkt ist die Rohteilecke links vorne, Z0 die Oberkante des Holzes. Rohteil 191,5 × 69,6 mm. Jede Klappe wird ganz fertig gefräst, die von der Rohteilecke am weitesten entfernte zuerst.
- `Klappen_innen_Fraesen_Holz4.dxf`: dieselbe Lage als Zeichnung (Layer `Kontur_aussen_Fraeser2,4`, `Rohteil`).
- `Klappen_innen_Laser_Filz.dxf`, `Klappen_innen_Laser_Leder.dxf`: Polster zum Laserschneiden, gleich groß wie die Klappe (wie im Modell), 1,5 mm Abstand, Layer `Laser_schneiden`.
- `klappen_innen.py`: erzeugt die Dateien neu (`python3 klappen_innen.py <Ordner>`).
