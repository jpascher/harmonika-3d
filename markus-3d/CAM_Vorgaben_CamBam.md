# CAM-Vorgaben nach Johanns CamBam-Fräsdaten

Stand 18.12.2026. Grundlage sind Johanns eigene CamBam-Dateien in `C:\ACAD-DWG` (1748 Dateien, rund 7500 verschiedene Arbeitsgänge aus den Harmonikas Tobias, Jürgen, Quirim, Andreas, Kugellager, Markus und weiteren, 2024–2025). Wenn in Fusion CAM gefräst wird, richten sich Vorschub, Eintauchen und Zustellung nach diesen Werten und nicht nach Fusion-Vorgaben oder Tabellenwerten.

## Maschine und NC-Ausgabe

Gesteuert wird mit Mach3, Postprozessor „Default“ beziehungsweise Mach3, metrisch (G21 G90 G64 G40). Je Arbeitsgang entsteht eine eigene NC-Datei mit T0, weil es keinen automatischen Werkzeugwechsel gibt. Die Sicherheitsebene liegt auf Z 3, angefahren wird bis Z 1 über der Oberkante, die Werkstückoberfläche ist Z 0. Die Drehzahl in der Datei (S1000 oder S25000) ist ohne Bedeutung, Johann stellt sie an der Spindel ein. Nullpunkt rechts unten an der Oberkante, X-Wege negativ, Y-Wege positiv. Bleche (Alu, Messing, FR4/Epoxy) werden im letzten Durchgang 0,4 mm tiefer in die Unterlage gefräst, weil die Maschine nicht ganz plan ist und diese Toleranz braucht (in CamBam: Alu 2 mm mit Zieltiefe −2,4). Durchgeschnittene Holzteile gehen aus demselben Grund 1 mm tiefer in die Unterlage. Haltestege verwendet Johann in CamBam nie; wo sie in Fusion trotzdem gewünscht sind (POM-Teile, Vorgabe vom 02.12.), bleiben sie.

## Werte je Material

Bei Holz (Stimmstöcke, Sohlen, Böden, Deckel, Leisten) fräst Johann mit 800 mm/min und taucht mit 300 mm/min ein, im Gegenlauf. Die Zustellung liegt meist bei 2 mm, mit dem 2,5-mm-Fräser bei 3 mm; dünne Teile bis 5 mm schneidet er mit dem 1,5-mm-Fräser oft in einem Durchgang durch. Taschen mit 2,4- und 2,5-mm-Fräsern fährt er schneller, mit 1500 mm/min.

Alu-Hebel (Blech 2,4 mm) werden mit dem 2-mm-Fräser im Gleichlauf in einem Durchgang ausgeschnitten, mit 100 bis 180 mm/min Vorschub und 100 mm/min Eintauchen. Für Schlichtgänge lässt er gelegentlich 0,15 mm Aufmaß stehen.

POM fräst er mit 800 mm/min und 300 mm/min Eintauchen, mit 1 mm Zustellung beim 1,5-mm-Fräser und 1,1 mm beim 4-mm-Fräser. FR4 beziehungsweise Epoxy (Griffstockleisten) läuft ebenfalls mit 800/300 und 2 mm Zustellung. Messing fräst er mit dem 2-mm-Fräser mit 400 bis 800 mm/min, 300 mm/min Eintauchen und nur 0,4 mm Zustellung. Für Stahl gibt es keine CamBam-Daten.

## Umsetzung

`markus-3d/diskant/fusion_POM_Fraesen/POM_Fraesen.py` übernimmt diese Werte in `BL_DATEN` (Holz 800/300/2, Alu 180/100/3, POM 800/300/1, FR4 800/300/2, Messing 400/300/0,4). Die Drehzahl bleibt dort als Platzhalter stehen, weil Fusion eine verlangt.
