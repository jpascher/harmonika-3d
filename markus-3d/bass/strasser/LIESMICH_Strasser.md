# Bassteil Strasser dreireihig (1955), traditionell

Erzeugen im Ordner `markus-3d/bass/strasser`: `python3 strasser_kb.py Bassteil_Strasser_traditionell.step`. Nur Kollisionsprüfung ohne STEP-Ausgabe: `NUR_PRUEFEN=1 python3 strasser_kb.py x.step`.

Der Bassteil ist eine Variante des Standard-Bassteils mit Helikon 4/5 (`../kugellager/kugel_bass2.py`). Der Aufbau ist derselbe, nur die Abmessungen kommen aus Johanns Strasser-Zeichnungen. Der Schnitt `Abmessungen.dxf` liefert die Höhen: Deckel 4 mm, Bassboden mit Oberseite Z 24, Basskammern 55 hoch bis Z 79, Hinterleiste 9 mm, Stirnwand 4 mm plus 2 mm Leiste (Stirnfläche Y 112), flacher Teiler bei Z 50 und das abgesenkte, schräge Begleiterbrett (Z 62 an der Stirnfläche, 6,7° zur Front ansteigend). Der Begleiterstimmstock steht senkrecht auf dem Brett und kippt dadurch leicht über die Kante zur Basskammer.

Der Deckel ist die feste Grundplatte über die ganze Fläche (300 × 185), der Rahmen steht darauf. Vorne ist der schmale, abnehmbare Teil (Y 120–180) mit den zwei Rosetten und dem runden Luftknopf in der Mitte. Die sechs Basskammern (Teilung 47) tragen Helikonplatten wie bei allen anderen Modellen: Rand oben auf den Wänden, Keil nach innen in die Kammer, dickes Ende vorne. Die Grundbassklappen sind sechseckig nach `strasser_boden.dxf`, die fünf Begleiter (Teilung 36) haben runde Klappen unter dem Brett, daneben die Luftklappe nach `strasser_boden2.dxf`.

Die Mechanik ist die des Standard-Bassteils: U-Achsen in Lagerschellen an der Stirnfläche der Basskammern, Grundbässe mit dem Knopfschenkel nach oben und dem Klappenschenkel unter den Bassboden, Begleiter gegensinnig mit dem Knopfschenkel nach unten und dem Klappenschenkel hinauf unter das Brett, Gelenkköpfe, Schenkelfedern, Tastenweg 6 mm. Belegung: Grundbassknopf i (untere Reihe, von links) auf Bassklappe i, Begleiterknopf j (obere Reihe) auf Begleiterklappe j, alle entkoppelt. Der Luftknopf drückt über eine Schubstange den Lufthebel (Profil des Standard-Bassteils, auf den kürzeren Weg zur Luftklappe gestaucht). Die Druckstange des mittleren Begleiters macht einen kleinen Bogen um die Luftknopf-Schubstange.

Auf der Front sitzt das Bassschild (Messing 1 mm). Die innere Knopfreihe (Begleiter) steht 7 mm höher und läuft in 7 mm hohen Messinghülsen, die auf das Schild gelötet sind. An den vier senkrechten Kastenecken sitzen die breiten Eckverzierungen aus `../../diskant/disk/muster/strasser_verdeck.dxf` (Edelstahl 0,5). In der Zeichnung liegen sie flach für das Fräsen, im Modell sind sie quer durch die Mitte geknickt und um die Ecke gelegt: 68 mm entlang der Ecke (Deckel und Rahmen, Z 0–68), je 23,25 mm auf Front bzw. Rückteil und Seite. Die schmalen (48 mm) gehören an den Diskant.

Alle Zeichnungen sind von außen gezeichnet; das Modell wird deshalb zum Schluss in X gespiegelt (wie beim Standard-Bassteil).

Die erste Fassung `strasser.py` / `mech_strasser.py` (flacher Boden, Platten verkehrt) ist überholt und bleibt nur zum Vergleich liegen.
