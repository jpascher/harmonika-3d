# Stimmstöcke beidseitig fräsen (ohne Fusion)

Die Stimmstöcke von Register zwei werden aus einem keilförmigen Rohteil (Sohlenseite 24 mm, oben 20 mm) von beiden Seiten gefräst. Dazwischen wird das Rohteil über die Stirnseite gewendet. Die Kammern und Abstufungen kommen unverändert aus den Fräs-DXF in `../Stimmstoecke`. Die Lage der Stöcke im Gehäuse (Abstand zur Innenwand, Neigung, Keilseite) stammt aus dem Modell und steht in `stimmstock_rahmen.json`. Das Skript `stimmstock_gcode.py` schreibt daraus je Reihe zwei Mach3-Dateien in `NC`.

Aufruf: `python3 stimmstock_gcode.py 1` (Reihe 1 bis 4). Gebraucht werden nur `ezdxf` und `shapely`. Mit `--seite 1` oder `--seite 2` entsteht nur eine Seite. Wurde ein Lauf unterbrochen, schreibt `--ab 4` eine Fortsetzung ab Z −4 in derselben Aufspannung (bis zu dieser Tiefe Fertiges wird nicht noch einmal gefahren).

Diese Fassung (21.12.2026) ersetzt für das keilförmige 20/24-Rohteil die frühere Variante in `../Stimmstoecke_ohne_Fusion`, die jede Seite auf einem eigenen 10-mm-Brett fräst.

## Aufspannung

Die 4 mm Unterlage kommt nur unter die 20-mm-Seite, dann liegt die Fläche, die gefräst wird, waagrecht. Die gefügte Sohlenkante liegt vorne am Y-Anschlag, die rechtwinklige linke Stirnseite am X-Anschlag. Der Nullpunkt ist links vorne oben an der Anschlagecke, Z 0 ist die Rohteiloberfläche.

Seite 1 ist die längere Stockseite (die Keilseite, zur Instrumentmitte hin). Das gilt in allen Reihen, weil alle Stöcke nach außen geneigt sind. Bei Reihe 1 liegen die langen Kammern auf Seite 1 rechts. Seite 1 fräst zuletzt die rechte Stirnkante bei X 371,1 (Gehäuse innen, wie der Boden), so tief der 17-mm-Fräser reicht (Z −16,5). Der Y-Anschlag darf dort nicht bis ans rechte Ende reichen, sonst trifft ihn der Fräser.

Danach ausspannen, den Rest rechts absägen und über die Stirnseite wenden. Die gefräste Stirnkante liegt dann am X-Anschlag, die Sohlenkante wieder vorne am Y-Anschlag, die Unterlage wieder unter der 20-mm-Seite. Seite 2 ist in X gespiegelt gerechnet.

## Was eingerechnet ist

Die beiden Seiten sind gegeneinander um die Stockneigung versetzt, gerechnet über die volle Sohlenstärke von 24 mm (Reihe 1: 2,18 mm, Reihe 2: 0, Reihe 3: 2,62 mm, Reihe 4: 5,24 mm). Die Sohlenecke der Keilseite liegt am Anschlag. Der Keil auf der anderen Seite bleibt stehen und wird von Hand abgenommen.

Die Sohlenkante steht beim Fräsen um den Keilwinkel (2,4°) schräg zum Anschlag. Bei einem 10 mm hohen Anschlag liegt die Ecke an der Fräsfläche deshalb 0,58 mm vor dem Anschlag. Das ist eingerechnet (Parameter `ANSCHLAG_H`).

Gefräst wird Tasche für Tasche: zuerst die Abstufungen, dann die Kammern von links nach rechts, jede ganz bis zu ihrem Boden. Jede Tasche wird in gleich großen Schritten von höchstens 3 mm zugestellt (Kammer 9,5: −2,375 / −4,75 / −7,125 / −9,5). Eine Kammer, die in einer schon gefrästen Abstufung liegt, beginnt bei deren Tiefe. Zwischen den Tiefen derselben Tasche taucht der Fräser direkt weiter ein, ohne hochzufahren.

Fräswerte nach den CamBam-Daten für Taschen mit dem 2,5-mm-Fräser: F1500, Eintauchen F300 senkrecht, Gegenlauf, seitlich 1 mm Bahnabstand. Die Stirnkante als Vollnut F800 mit Zustellung 2. Sicherheitshöhe Z 4,5, Anfahrhöhe zwischen den Taschen Z 2,5. Die Dateien enthalten keine Kommentare, weil Mach3 sonst "nested comment found" meldet; die Aufspannung steht deshalb nur hier.

Von Hand bleiben die Oberkante, der Keil an der Sohlenkante der Gegenseite und die Ausnehmungen für die Koppelstangen.

## Geprüft

Der G-Code wurde zurückgelesen und in Fräsreihenfolge nachgerechnet: kein Schritt tiefer als 3 mm ins Material, kein Eilgang im Material, nirgends zu viel, stehen bleiben nur die Innenecken mit R 1,25. Reihe 1 ist am 21.12.2026 so gefräst worden. Die Mittelwand zwischen zwei gegenüberliegenden 9,5-mm-Kammern beträgt oben 1 mm (bei genau 20 mm Rohteil), zur Sohle hin mehr. Vor dem ersten Lauf trotzdem in CAMotics ansehen.
