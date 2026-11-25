---
date: 2026-11-25
description: "Libera Suite gibt Word-Dokumente deutlich näher an Word wieder: von 69,8 auf 84,6 von 100 bei unseren Testdokumenten. Und beim Speichern bleibt viel mehr von dem erhalten, was in einer Datei steckt."
---

# Dieselbe Seite wie in Word, und dieselbe Datei nach dem Speichern

Sie schicken einen in Word geschriebenen Brief an jemanden, der Libera Suite nutzt. Passt er noch auf eine Seite? Steht die Adresse noch im Fenster des Umschlags? Und wenn ein Datum geändert und der Brief zurückgeschickt wird: Ist alles andere noch in der Datei?

Das sind zwei gute Fragen, und wir messen jetzt beide.

- **Auf der Seite:** dreißig Testdokumente, jedes mit dem PDF verglichen, das Word daraus macht. Der Wert stieg von **69,8 auf 84,6 von 100**. Alle dreißig haben die richtige Seitenzahl.
- **In der Datei:** 6.624 Eigenschaften von Word-, PowerPoint- und Excel-Dateien, gespeichert und einzeln wieder gesucht. **6.484 bleiben erhalten, 98 %**, darunter alle 1.065, die wir an Diagrammen prüfen.

[Die Seiten vorher und nachher, auf Englisch](/en/develop/fidelity/gallery/){ .md-button .md-button--primary }

!!! note "In Arbeit"

    Diese Arbeit läuft noch, und wir kommen stetig voran: Jeder Schritt wird gemessen und dann durch Tests abgesichert. Die folgenden Verbesserungen kommen mit Libera Suite 0.8. Weitere folgen.

## Auf der Seite

| Word | Vorher | Jetzt |
|---|---|---|
| [![Ein Brief, von Word](/en/develop/fidelity/s06-word.webp)](/en/develop/fidelity/s06-word.webp) | [![Der Brief vorher](/en/develop/fidelity/s06-before.webp)](/en/develop/fidelity/s06-before.webp) | [![Der Brief jetzt](/en/develop/fidelity/s06-after.webp)](/en/develop/fidelity/s06-after.webp) |

- **Ein einseitiger Brief bleibt auf einer Seite**, Adresse und Datum dort, wo Word sie setzt.
- **Beträge stehen untereinander**, am Dezimaltrennzeichen ausgerichtet, in Angeboten, Rechnungen und Haushaltsplänen.
- **Text wird getrennt**, auf Deutsch, Englisch, Französisch, Spanisch, Italienisch und Niederländisch, wenn das Dokument es verlangt.
- **Buchstaben werden unterschnitten**, wie es Word-Dokumente seit 2023 standardmäßig verlangen: Die Zeilen brechen dort um, wo Word sie umbricht. Das gilt auch für Folien.
- **Spalten sind ausgeglichen**: Sie enden dort, wo die von Word enden, eine Überschrift bleibt bei ihrem Text und ein Foto bei seiner Bildunterschrift.
- **Doppelseitige Berichte behalten ihre Leerseiten**, damit ungerade Seiten auf der Vorderseite bleiben.
- **Ausgeblendeter Text ist ausgeblendet**, zum Beispiel die Lösungen eines Arbeitsblatts.

Wo wir uns bei einer Regel von Word nicht sicher waren, haben wir Word gefragt: einundsechzig kleine Dokumente mit je einer Frage, deren Antworten zu unseren Regeln wurden.

## In der Datei

Die Regel lautet: **Beim Speichern geht nichts verloren.** Um uns daran zu halten, sind wir den Standard durchgegangen, der die Dateien von Word, PowerPoint und Excel festlegt, und prüfen nun 6.624 Eigenschaften und Werte, jede einzeln. Viel mehr als zuvor übersteht das Speichern:

- **Diagramme**, die Sie nicht ändern, bleiben, wie sie waren, auch Blasen- und 3D-Diagramme, mit ihren Arbeitsmappen und Farben.
- **Alle Rahmen- und Unterstreichungsarten**, von doppelt über gepunktet bis gewellt.
- **Ausgeblendete Formen, Bilder und Tabellenzeilen.**
- **Abschnitte, Übergänge und Effekte** einer Präsentation.
- **Lesehilfen** über japanischem und chinesischem Text, bedingte Trennstriche und Symbole.
- **TIFF-Bilder und eingebettete Arbeitsmappen**, wie sie waren.
- **Die in ein Dokument eingebetteten Schriften**, mit den Einzelheiten von Formatvorlagen, Designs und Einstellungen.

Was der Editor nicht kennt, bewahrt er jetzt auf und schreibt es wieder zurück. Diese Tests laufen mit allen anderen: Was heute erhalten bleibt, bleibt es auch morgen.

## Wie es weitergeht

Als Nächstes nehmen wir mehr Dokumente in mehr Sprachen auf. Präsentationen und Arbeitsmappen werden mit PowerPoint und Excel verglichen, und OpenDocument-Dateien durchlaufen dieselben Tests. Auch Diagramme, SmartArt und Animationen stehen auf der Liste. Die neuen Zahlen veröffentlichen wir, sobald sie da sind.

Die dreißig Dokumente und das Werkzeug zum Seitenvergleich stammen von [ElixirOffice](https://github.com/leag1234/elixiroffice), einer weiteren auf Euro-Office aufbauenden Suite; vielen Dank an das Team. [Fidelity to Word](/en/develop/fidelity/), auf Englisch, erklärt, wie gemessen wird.
