# Fräsdaten Registervariante „zwei“ (Nockenscheiben), Stand 18.12.2026

Alle Teile der Registervariante „zwei“ sind in Fusion CAM angelegt und als NC-Dateien (Mach3, .tap) geschrieben, je Teil und Werkzeug eine Datei. Werkzeugnummern im Dateinamen: T2 = 2-mm-Schaftfräser, T15 = 1,5-mm-Schaftfräser, T25 = 2,5-mm-Schaftfräser (17 mm lang), T12 = 1,2-mm-Bohrer. Nullpunkt wie gewohnt rechts vorne oben, Langseite in X.

Teile/NC enthält die Flachteile: Nockenscheiben R und M samt Distanzscheibe (Stahl 2 mm), Schenkel der beiden Wellen, Schubstangen, Deckel der Wellenstützen (Messing 1 mm), die POM-Teile (Wellenstützen hinten und vorne, Stangenlager, Grundplatte) und die acht Schieberstreifen (FR4 0,6 mm, mit geschlossenen Langlöchern und ohne Steg dazwischen). Boden/NC enthält den Diskantboden, Sohlen/NC die vier Stimmstocksohlen, Stimmstoecke/NC die vier Stimmstöcke, je Vorder- und Rückseite, mit angefügtem Keil.

Von Hand bleiben die Bohrungen quer zur Platte: die Schrauben von oben in die Wellenstützen und das Stangenlager, die Führungsstifte D2 im Stangenlager, die Senkungen der Grundplatte. Wellen, Zapfen, Stifte, Kugellager und Schrauben sind Dreh- bzw. Kaufteile.

Die Eingaben (flachgelegte STEP-Teile und Listen) erzeugt `fusion_POM_Fraesen/zwei_export.py`, die CAM-Dokumente legt das Fusion-Skript POM_Fraesen mit `modus.txt = zwei` an. Wegen der 10-Dokumente-Grenze werden die CAM-Dokumente nicht gespeichert; maßgeblich sind die NC-Dateien.
