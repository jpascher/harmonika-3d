# Fräsdaten Registervariante „zwei“ (Nockenscheiben), Stand 18.12.2026 vormittags

Alle Teile der Registervariante „zwei“ sind in Fusion CAM angelegt und als NC-Dateien (Mach3, .tap) geschrieben, je Teil und Werkzeug eine Datei. Werkzeugnummern im Dateinamen: T2 = 2-mm-Schaftfräser, T15 = 1,5-mm-Schaftfräser, T25 = 2,5-mm-Schaftfräser (17 mm lang), T95 = 0,95-mm-Bohrer. Nullpunkt wie gewohnt rechts vorne oben, Langseite in X.

Teile/NC enthält die Flachteile: Nockenscheiben R und M samt Distanzscheibe (Stahl 2 mm), Schenkel der beiden Wellen und Schubstangen (Messing 1 mm), die POM-Teile aus 5 mm (Wellenstützen hinten und vorne, Stangenlager) und die acht Schieberstreifen (FR4 0,6 mm, geschlossene Langlöcher, ohne Steg dazwischen). Die Wellenstützen haben keinen Deckel mehr: die Wellen laufen in seitlichen Bohrungen, unten seitlich sitzt je eine Lasche, die von oben verschraubt wird. Das Stangenlager hat nach oben offene Schlitze und ebenfalls Laschen; die Bohrung für den Führungsstift wird nachträglich von Hand gebohrt.

Boden/NC enthält den Diskantboden. Die POM-Grundplatte entfällt, die vier Langlöcher für die Zapfenspitzen sind direkt als 2,5 mm tiefe Taschen im Boden gefräst; dazu zwei 1-mm-Bohrmarken für die Laschenschrauben der vorderen Wellenstütze (die hintere Stütze und das Stangenlager sitzen auf der Verstärkungsleiste).

Sohlen/NC enthält die vier Stimmstocksohlen (Holz 3 mm, ohne Vertiefung) und acht FR4-Leisten 0,8 mm, je Sohle zwei, die unter die Sohle geklebt werden und die Schieber seitlich führen (0,2 mm Luft über den Schiebern). Stimmstoecke/NC enthält die vier Stimmstöcke, je Vorder- und Rückseite, mit angefügtem Keil.

Von Hand bleiben die Schraubenlöcher in den Laschen, die Führungsstiftbohrung im Stangenlager und die Senkungen. Wellen, Zapfen, Stifte, Kugellager und Schrauben sind Dreh- bzw. Kaufteile.

Die Eingaben erzeugen `fusion_POM_Fraesen/zwei_export.py` (Mechanikteile, Schieber) und `fusion_POM_Fraesen/sohlen_boden_export.py` (Boden, Sohlen, Leisten); die CAM-Dokumente legt das Fusion-Skript POM_Fraesen mit `modus.txt = zwei` an, `offen:speichern:<Zusatz>` speichert sie. In Fusion liegen sie im Projekt Stimmstock als Register_zwei_*_Fraesen_18-12 bzw. _18-12_v2 (die v2-Fassungen gelten für Teile, Boden, Sohlen und Leisten).
