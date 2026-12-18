# Fräsdaten Registervariante „zwei“ (Nockenscheiben), Stand 18.12.2026 nachmittags

Alle Teile der Registervariante „zwei“ sind in Fusion CAM angelegt und als NC-Dateien (Mach3, .tap) geschrieben, je Teil und Werkzeug eine Datei. Werkzeugnummern im Dateinamen: T2 = 2-mm-Schaftfräser, T15 = 1,5-mm-Schaftfräser, T25 = 2,5-mm-Schaftfräser (17 mm lang), T95 = 0,95-mm-Bohrer. Vorschub, Eintauchen und Zustellung folgen Johanns CamBam-Fräsdaten (siehe `markus-3d/CAM_Vorgaben_CamBam.md`): Holz, POM und FR4 800/300 mm/min, Messing 400/300, Alu 180/100; die Drehzahl stellt Johann an der Spindel ein.

Der Nullpunkt liegt an der Ecke des Rohteils, rechts vorne oben, nie an einem Teil. Liegen mehrere Teile in einem Rohteil, sitzt das breiteste vorne an der Bezugskante und gefräst wird von hinten nach vorne, so dass jedes Teil beim letzten Schnitt noch am vollen Material hängt. Die Nummer im Dateinamen (01, 02 …) ist die Fräsreihenfolge im Rohteil; Innenkonturen laufen immer vor der Außenkontur, auch wenn dafür ein Werkzeug zweimal vorkommt. Durchgeschnitten wird im letzten Durchgang in die Unterlage, weil die Maschine nicht ganz plan ist: Bleche (Stahl, Messing, FR4) und POM 0,4 mm, Holz 1 mm.

Teile/NC enthält die Flachteile: Nockenscheiben R und M samt Distanzscheibe (Stahl 2 mm), Schenkel der beiden Wellen und Schubstangen (Messing 1 mm), die POM-Teile aus 5 mm (Wellenstützen hinten und vorne, Stangenlager) und die acht Schieberstreifen (FR4 0,6 mm). Sohlen/NC enthält die vier Stimmstocksohlen (Holz 3 mm) und die acht FR4-Leisten 0,8 mm unter den Sohlen.

Der Diskantboden (Boden/NC) wird von außen gefräst. Die vier Langlöcher für die Zapfenspitzen gehen durch den Boden und werden außen nachträglich abgedeckt; die zwei D1-Bohrungen für die Laschenschrauben der vorderen Wellenstütze gehen ebenfalls durch. Um jede Klappe ist ihr Außenmaß als Nut gefräst, 1 mm tief und 1,6 mm breit, mit dem 1,5-mm-Fräser. Weil die Klappen gegenüber dem Gehäuse nicht mehr mittig sitzen, ist das Verdeck an beiden Enden je 4,7 mm länger und die Verdeckstützen sitzen mit den Seitenwänden weiter außen; das Gehäuse bleibt 380,1 mm.

Schweisslehre_Wellen enthält die Schweißschablone der beiden Registerwellen (DXF für CamBam und Maßtabelle): die Welle D2,4 liegt in einer an beiden Enden geschlossenen Nut, die vier Zapfen D1,5 quer dazu, in der Schablone 5 mm länger als im Modell; ein Strich in jeder Zapfennut zeigt das Sollende, auf das nach dem Schweißen gekürzt wird.

Die Diskantmechanik (Alu-Hebel abgewickelt und verschachtelt, Holzteile mit Schablonen, Griffstock Teil 1/2, Kunststoffteil) ist für die verschobenen Klappen neu gerechnet. Sie liegt wegen der Größe nicht im Repo, sondern unter `C:\ACAD-DWG\0-Markus-3D\Fraesen\Register_zwei\Diskantmechanik`, das ganze Modell daneben als STEP.

Von Hand bleiben die Schraubenlöcher in den Laschen, die Führungsstiftbohrung im Stangenlager und die Senkungen. Wellen, Zapfen, Stifte, Kugellager und Schrauben sind Dreh- bzw. Kaufteile.

Die Eingaben erzeugen `fusion_POM_Fraesen/zwei_export.py` (Mechanikteile, Schieber) und `fusion_POM_Fraesen/sohlen_boden_export.py` (Boden von außen, Sohlen, Leisten), die Schablone `fusion_POM_Fraesen/wellen_lehre.py`; die CAM-Dokumente legt das Fusion-Skript POM_Fraesen mit `modus.txt = zwei` (oder `zwei:boden` usw.) an.
