# Bassteil Strasser dreireihig (1955)

Erzeugen im Ordner `markus-3d/bass/strasser`: `python3 strasser.py Bassteil_Strasser_vN.step`. Ohne Mechanik (schneller, zum Prüfen von Gehäuse und Kammern): `OHNE_MECHANIK=1 python3 strasser.py ...`.

Der Bassteil wird direkt aus Johanns Strasser-Zeichnungen (0-strasser-55/Bassteil) aufgebaut. Das Gehäuse misst 300 × 185 (Rohmaß 302 × 187) bei 68 mm Rahmenhöhe. Die Front mit sechs Hörnern und den Knopfbohrungen kommt aus `strasser_front.dxf`, darauf sitzt das Bassschild aus `strasser_bassschild.dxf` (1 mm, mit Fenstern und Bohrungen). Unten liegen sechs Grundbassknöpfe Ø11, oben fünf Begleiterknöpfe Ø10, beide mit 20 mm Teilung. Der Bassdeckel nach `strasser_deckel.dxf` ist zweigeteilt: vorne ein schmaler, abnehmbarer Teil mit den zwei Rosetten und dem Luftknopf in der Mitte, dahinter der feste Teil.

Der Boden (4 mm, Z 34,5–38,5 wie bei 340 schmal) trägt hinten die sechs sechseckigen Grundbassklappen aus `strasser_boden.dxf` über sechs Basskammern mit 47 Teilung (`strasser_trennwand.dxf`, Höhe 55). Vorne liegen die fünf gleichen Begleiter Ø18 mit 36 Teilung und die Luftklappe (`strasser_boden2.dxf`). Der Begleiterstimmstock (`strasser_begleiter.dxf`, je Begleiter zwei Kammern auf beiden Seiten) sitzt auf einem Keil, also auf einem abgeschrägten Bodenteil, und ist oben um 7° zur Front geneigt.

Die Mechanik (`mech_strasser.py`) sitzt wie bei Marie über der Stirnwand der Basskammern: Achsen Ø2,4 in hohen Lagerböcken auf dem Boden, Achshöhe Z 17,4 in der Mitte des Mechanikraums. Die Grundbassklappen liegen hinter ihrer Achse, ihre Schenkel zeigen zum Boden (Gelenk Z 27). Die Begleiterklappen liegen vor der Achse, ihre Schenkel zeigen zum Deckel (Gelenk Z 7,8). Bei 6 mm Tastenweg und rund 10 mm Schenkellänge drehen die Achsen um etwa 36°. Die Grundbass-Schubstangen laufen unten in den Gassen zwischen den Begleiterklappen nach hinten. Der Luftknopf drückt eine Wippe, die die Luftklappe öffnet. Rückdruckfedern sind noch nicht eingebaut. Geprüft wird in Ruhe, mit jeder Taste einzeln gedrückt und mit allen Tasten zugleich (samt Luftknopf).

Stand 30.11.2026: v1, ohne Kollisionen.
