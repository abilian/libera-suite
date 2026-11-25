---
date: 2026-11-25
description: "Ihre Microsoft-Office-Dokumente in Libera Suite: wie wir dafür sorgen, dass die Seiten gleich aussehen und beim Speichern alles erhalten bleibt."
---

# Wie wir die Kompatibilität mit Microsoft Office sicherstellen

Wenn Sie überlegen, Microsoft Office zu verlassen, haben Sie wahrscheinlich eine Frage: Was wird aus meinen Dokumenten? Sie haben sie über Jahre angesammelt, und andere werden Ihnen weiterhin ihre schicken.

Die Datei zu öffnen ist der leichte Teil. Wichtiger ist alles andere. Sieht die Seite, die Folie oder das Blatt so aus, wie sie angelegt wurden? Und wenn Sie das Dokument speichern und zurückschicken: Ist noch alles da?

So sorgen wir dafür. Wir beginnen mit einem einzigen Leerraum.

## Der Abstand über dem Datum

Ein Nachbarschaftsverein schreibt an die Stadtverwaltung. In Word passt der Brief auf eine Seite. In Libera Suite 0.7 braucht er zwei.

Schuld ist ein Abstand über dem Datum. Der Brief verlangt ihn, aber Word lässt ihn weg: Vor dem Datum steht nur die Adresse, und die steht in einem Rahmen. In diesem Fall beginnt Word den Text ganz oben auf der Seite. In der Datei steht davon nichts. Man muss es wissen.

| Word | Vorher | Jetzt |
|---|---|---|
| [![Ein Brief, von Word](/en/develop/fidelity/s06-word.webp)](/en/develop/fidelity/s06-word.webp) | [![Der Brief vorher](/en/develop/fidelity/s06-before.webp)](/en/develop/fidelity/s06-before.webp) | [![Der Brief jetzt](/en/develop/fidelity/s06-after.webp)](/en/develop/fidelity/s06-after.webp) |

Jetzt wissen wir es, und in Version 0.8 passt der Brief wieder auf eine Seite. Kompatibilität besteht vor allem daraus: aus einer langen Liste von Gewohnheiten, die Word, Excel und PowerPoint im Laufe der Jahre angenommen haben und auf die sich längst alle Dokumente verlassen.

## Eine Frage nach der anderen

Eine Regel, die man aus einem Brief errät, kann für den nächsten falsch sein. Deshalb schreiben wir winzige Dokumente, die Word je eine einzige Frage stellen. Spielt es eine Rolle, wo auf der Seite der Rahmen steht? Gilt für ein älteres Dokument dieselbe Regel? Word öffnet jedes davon und druckt es, und damit haben wir die Antwort.

Angefangen haben wir mit Word. Einundsechzig Fragen haben wir bisher gestellt, und vier unserer Vermutungen erwiesen sich als falsch. Bei vierundzwanzig Fragen ging es darum, wann Word eine leere Seite einfügt. Bei allen vierundzwanzig sind unsere Seiten jetzt dieselben wie die von Word.

## Punkte für jede Seite

Dreißig längere Dokumente (Briefe, Angebote, Lebensläufe, Stadtteilzeitungen, Berichte) durchlaufen sowohl Word als auch Libera Suite, und ein Programm vergleicht die Ergebnisse Seite für Seite. Anfang der Woche standen wir bei **69,8 von 100**. Heute sind es **84,6**. Alle Dokumente haben die richtige Seitenzahl. Präsentationen und Arbeitsmappen werden genauso mit PowerPoint und Excel verglichen und erhalten jeweils eine eigene Wertung. Von vierundzwanzig Präsentationen sind zwölf schon näher an PowerPoint als zuvor.

Wir sehen uns die Seiten auch selbst an. Eine Korrektur dieser Woche sorgt dafür, dass ein Arbeitsblatt die ausgeblendeten Lösungen nicht mehr mitdruckt. Sie brachte einen Hundertstelpunkt. Fragen Sie eine Lehrerin, was sie wert war.

[Weitere Seiten, vorher und nachher, auf Englisch](/en/develop/fidelity/gallery/){ .md-button .md-button--primary }

## Speichern ohne Verlust

Eine falsche Seite fällt sofort auf. Fehlt etwas in einer Datei, merkt man es nicht, ob es nun ein Rahmen in Word ist, eine Zeilenhöhe in Excel oder ein Übergang in PowerPoint. Präsentationen lassen sich zum Beispiel in Abschnitte gliedern. Keine unserer Testpräsentationen hatte welche, also konnte uns auch keine zeigen, dass sie beim Speichern verloren gingen.

Daraus haben wir gelernt, uns nicht auf die Dokumente zu verlassen, die wir gerade haben. Wir sind vom Standard ausgegangen, der die Dateien von Word, PowerPoint und Excel festlegt, und haben aufgelistet, was ein Dokument enthalten kann: bisher 6.624 Eigenschaften und Werte. Wir probieren jetzt jede einzelne aus und sehen nach, ob sie nach dem Speichern noch da ist. Bei **98 %** ist das so. Das Ziel sind alle. Auch die Abschnitte bleiben natürlich erhalten.

## Die nächsten Schritte

Es bleibt viel zu tun, aber die Arbeit geht schnell voran. Diese Verbesserungen kommen mit Libera Suite 0.8. Außerdem haben wir gerade 180 neue Testdokumente in neun Sprachen geschrieben, darunter Präsentationen und Arbeitsmappen, um herauszufinden, was wir danach verbessern sollten.

Sie können helfen: Wenn eines Ihrer Dokumente hier anders aussieht als in Office, [schicken Sie es uns](../feedback.md). Wie wir genau messen, steht unter [Fidelity to Word](/en/develop/fidelity/), auf Englisch.
