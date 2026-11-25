---
date: 2026-11-25
description: "Libera Suite maakt Word-documenten veel meer op zoals Word: van 69,8 naar 84,6 op 100 bij onze testdocumenten. En bij het opslaan blijft veel meer bewaard van wat er in een bestand zit."
---

# Dezelfde pagina als Word, en hetzelfde bestand na het opslaan

Je stuurt een brief uit Word naar iemand die Libera Suite gebruikt. Past hij nog op één pagina? Staat het adres nog achter het venster van de envelop? En als diegene een datum wijzigt en de brief terugstuurt, zit al het andere dan nog in het bestand?

Twee goede vragen, en we meten ze nu allebei.

- **Op de pagina:** dertig testdocumenten, elk vergeleken met de pdf die Word ervan maakt. De score ging van **69,8 naar 84,6 op 100**. Alle dertig hebben het juiste aantal pagina's.
- **In het bestand:** 6.624 eigenschappen van Word-, PowerPoint- en Excel-bestanden, opgeslagen en daarna een voor een teruggezocht. **6.484 blijven bewaard, 98 %**, waaronder alle 1.065 die we op grafieken proberen.

[Bekijk de pagina's voor en na, in het Engels](/en/develop/fidelity/gallery/){ .md-button .md-button--primary }

!!! note "Werk in uitvoering"

    Dit is werk in uitvoering, en we gaan gestaag vooruit: elke stap wordt gemeten en daarna door de tests beschermd. De verbeteringen hieronder komen in Libera Suite 0.8. Er volgen er meer.

## Op de pagina

| Word | Voorheen | Nu |
|---|---|---|
| [![Een brief, door Word](/en/develop/fidelity/s06-word.webp)](/en/develop/fidelity/s06-word.webp) | [![De brief voorheen](/en/develop/fidelity/s06-before.webp)](/en/develop/fidelity/s06-before.webp) | [![De brief nu](/en/develop/fidelity/s06-after.webp)](/en/develop/fidelity/s06-after.webp) |

- **Een brief van één pagina blijft op één pagina**, met het adres en de datum waar Word ze zet.
- **Bedragen staan onder elkaar**, uitgelijnd op het decimaalteken, in offertes, facturen en begrotingen.
- **Tekst wordt afgebroken**, in het Nederlands, Engels, Frans, Duits, Spaans en Italiaans, als het document erom vraagt.
- **Letters worden gekernd**, zoals Word-documenten sinds 2023 standaard vragen: regels breken af waar Word ze afbreekt. Dat geldt ook voor dia's.
- **Kolommen zijn in evenwicht**: ze eindigen waar die van Word eindigen, een kop blijft bij zijn tekst en een foto bij zijn bijschrift.
- **Dubbelzijdige verslagen houden hun lege pagina's**, zodat oneven pagina's op de voorkant van het vel blijven.
- **Verborgen tekst is verborgen**, bijvoorbeeld de antwoorden van een werkblad.

Waar we niet zeker waren van een regel van Word, hebben we het Word gevraagd: eenenzestig kleine documenten met elk één vraag, en de antwoorden werden onze regels.

## In het bestand

De regel is dat **er bij het opslaan niets verloren gaat**. Om ons daaraan te houden zijn we de standaard doorgelopen die de bestanden van Word, PowerPoint en Excel vastlegt, en proberen we nu 6.624 eigenschappen en waarden, een voor een. Veel meer dan voorheen overleeft het opslaan:

- **Grafieken** die je niet wijzigt, blijven zoals ze waren, ook bellen- en 3D-grafieken, met hun werkmappen en kleuren.
- **Alle rand- en onderstrepingsstijlen**, van dubbel en gestippeld tot golvend.
- **Verborgen vormen, afbeeldingen en tabelrijen.**
- **Secties, overgangen en effecten** van een presentatie.
- **Leeshulp** boven Japanse en Chinese tekst, zachte afbreekstreepjes en symbolen.
- **TIFF-afbeeldingen en ingesloten werkmappen**, zoals ze waren.
- **De in een document ingesloten lettertypen**, met de details van stijlen, thema's en instellingen.

Wat de editor niet kent, bewaart hij nu en schrijft hij weer terug. Deze tests draaien mee met alle andere: wat vandaag bewaard blijft, blijft dat morgen ook.

## Wat er nu komt

We voegen meer documenten toe, in meer talen. Presentaties en werkmappen worden vergeleken met PowerPoint en Excel, en OpenDocument-bestanden doorlopen dezelfde tests. Grafieken, SmartArt en animaties staan ook op de lijst. De nieuwe cijfers publiceren we zodra ze er zijn.

De dertig documenten en het hulpmiddel om pagina's te vergelijken komen van [ElixirOffice](https://github.com/leag1234/elixiroffice), een andere suite op basis van Euro-Office; dank aan de makers. [Fidelity to Word](/en/develop/fidelity/), in het Engels, legt uit hoe er gemeten wordt.
