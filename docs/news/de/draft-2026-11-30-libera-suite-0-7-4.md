---
date: 2026-11-30
description: Libera Suite 0.7.4 erstellt ausfüllbare PDF-Formulare in Libera Words, trennt Wörter am Zeilenende und druckt Dokumente, Präsentationen und Arbeitsmappen viel näher an Office, gemessen an Office selbst.
---

# Libera Suite 0.7.4: Formulare, Silbentrennung und Seiten wie in Office

Libera Suite 0.7.4 ist erschienen. Sie erstellt ausfüllbare PDF-Formulare, trennt Wörter am Zeilenende in sechs Sprachen und setzt und druckt vor allem Dokumente aus Word, Excel und PowerPoint viel mehr so, wie Office es tut. Jede Korrektur wurde an Office für Windows gemessen, an Dokumenten, die wir selbst erstellt haben, und an Dokumenten aus dem Netz, wie [dieselbe Seite wie Word](2026-11-25-the-same-page-as-word.md) erzählt hat.

[Libera Suite installieren](../main/install.md){ .md-button .md-button--primary }

## Neu

- **Ausfüllbare PDF-Formulare, erstellt in Libera Words.** **Datei > Neu > Formular**, oder *Formular* im Startfenster, öffnet ein leeres Formular mit der Registerkarte **Formulare**: Textfelder, Listen, Kontrollkästchen, Optionsfelder, Bilder und mehr. Es wird als PDF gespeichert, dessen Felder jeder PDF-Reader ausfüllen kann. Ein in Libera Suite oder Euro-Office erstelltes Formular öffnet sich zum Ausfüllen, mit **Nächstes Feld** und **Felder löschen**; **Datei > Formular bearbeiten** ändert es. [Mit Dokumenten arbeiten](../guide/documents.md#forms) beschreibt die Einzelheiten.
- **Silbentrennung.** **Layout > Trennen** funktioniert jetzt in Libera Words, auf Englisch, Französisch, Deutsch, Spanisch, Italienisch und Niederländisch, und ein Dokument, das sie verlangt, wird mit Trennungen angezeigt und gedruckt, in Spalten so oft wie in Word.

## Word-Dokumente

- **Seiten brechen dort um, wo Word sie umbricht**, in mehr Dokumenten: ausgeglichene Spalten enden dort, wo die von Word enden, ungerade Seiten bleiben auf der Vorderseite, Buchstaben werden unterschnitten, wie Word sie unterschneidet, und Aufzählungen sind so hoch wie in Word.
- **Bilder und Textfelder bleiben bei ihrem Absatz** in Spalten, Fußnoten unter Spalten werden gedruckt, und eine Fußzeile, die Word in eine Tabelle gesetzt hat, steht unten auf der Seite.
- **Verborgener Text ist verborgen**, Rahmen behalten Rahmenlinien und Hintergrund über ihre ganze Höhe, Beträge richten sich an einem Dezimaltabulator aus, und doppelte, gestrichelte und gepunktete Rahmen werden gezeichnet, wie Word sie zeichnet.

## Arbeitsmappen, gedruckt wie in Excel

- **Seiten werden wie in Excel geschnitten und geordnet**: Spalten und Zeilen werden in Excels Größen gedruckt, ein breites Blatt erst nach unten, dann nach rechts, keine leere Seite wird gedruckt, und umbrochener Text hat Excels Zeilenabstand. Ein Blatt, das auf zusätzliche Seiten lief, hat jetzt so viele Seiten wie in Excel.
- **Jedes Blatt steht im PDF einer Arbeitsmappe**, Zahlen und Datumsangaben sind die Ihrer Region, und gedrehter Text in einer Zelle wird gedruckt.

## Präsentationen und Diagramme

- **Diagramme sehen aus wie in Office**: Zeichnungsfläche, Titel, Legende, Achsen und Beschriftungen von Kreisdiagrammen dort, wo Office sie setzt, und Teile eines Diagramms ohne eigenen Titel benannt, wie Office sie benennt.
- **Folien** behalten ihre Zeilen dort, wo PowerPoint sie hat, und ein PDF lässt ausgeblendete Folien weg.

## Speichern behält mehr

Was der Editor nicht kennt, bleibt beim Speichern erhalten: von 6.624 Eigenschaften der Office-Formate, einzeln geprüft, kommen 98 % zurück. Ausgeblendete Formen, Abschnitte einer Präsentation, Unterstreichungs- und Rahmenstile bleiben; Folien, die niemand bearbeitet hat, werden unverändert gespeichert; und eine OpenDocument-Datei ändert sich nur dort, wo sie bearbeitet wurde.

## Schriften

Georgia, Century Gothic, Verdana, Tahoma, Segoe UI und andere Office-Schriften haben freie Ersatzschriften mit denselben Zeilenhöhen, sodass Seiten wie in Office umbrechen, wo diese Schriften nicht installiert sind. Arabisch wird gezeichnet, auch wenn der Rechner keine arabische Schrift hat. Und eine Arbeitsmappe mit Tabulatoren in ihren Zellen zeigt manche Buchstaben mit Akzent nicht mehr falsch an, wo Arial nicht installiert ist.

[Was heute funktioniert](../main/status.md) zeigt, was fertig ist, was halb fertig ist und was noch nicht begonnen wurde, und [die Roadmap](/en/develop/roadmap/), auf Englisch, sagt, was als Nächstes kommt.

## Ihre Rückmeldung

Jede Meldung zählt. Am nützlichsten ist ein Dokument, das falsch dargestellt wird, an Ihre Nachricht angehängt, zusammen mit der Ausgabe von `libera --diagnose`. [Rückmeldung](../feedback.md) erklärt, wie Sie uns erreichen.

*Abilian*
