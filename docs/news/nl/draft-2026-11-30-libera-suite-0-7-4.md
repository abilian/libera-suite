---
date: 2026-11-30
description: Libera Suite 0.7.4 maakt invulbare pdf-formulieren in Libera Words, breekt woorden af aan het eind van een regel en drukt documenten, presentaties en werkmappen veel dichter bij Office af, gemeten tegen Office zelf.
---

# Libera Suite 0.7.4: formulieren, woordafbreking en pagina's zoals die van Office

Libera Suite 0.7.4 is uit. Ze maakt invulbare pdf-formulieren, breekt woorden af in zes talen, en zet en drukt vooral documenten uit Word, Excel en PowerPoint veel meer zoals Office dat doet. Elke correctie is gemeten tegen Office voor Windows, op documenten die we zelf maakten en op documenten van het web, zoals [dezelfde pagina als Word](2026-11-25-the-same-page-as-word.md) vertelde.

[Libera Suite installeren](../main/install.md){ .md-button .md-button--primary }

## Nieuw

- **Invulbare pdf-formulieren, gemaakt in Libera Words.** **Bestand > Nieuw > Formulier**, of *Formulier* in het startvenster, opent een leeg formulier met het tabblad **Formulieren**: tekstvelden, lijsten, selectievakjes, keuzerondjes, afbeeldingen en meer. Het wordt opgeslagen als een pdf waarvan elke pdf-lezer de velden kan invullen. Een formulier gemaakt in Libera Suite of Euro-Office opent om ingevuld te worden, met **Volgend veld** en **Velden wissen**; **Bestand > Formulier bewerken** wijzigt het. [Werken met documenten](../guide/documents.md#forms) geeft de details.
- **Woordafbreking.** **Pagina-indeling > Woordafbreking** werkt nu in Libera Words, in het Engels, Frans, Duits, Spaans, Italiaans en Nederlands, en een document dat erom vraagt wordt met afgebroken woorden getoond en afgedrukt, in kolommen even vaak als in Word.

## Word-documenten

- **Pagina's breken waar Word ze breekt**, in meer documenten: gebalanceerde kolommen eindigen waar die van Word eindigen, oneven pagina's blijven aan de voorkant van het vel, letters krijgen kerning zoals in Word, en lijsten met opsommingstekens zijn even hoog als in Word.
- **Afbeeldingen en tekstvakken blijven bij hun alinea** in kolommen, voetnoten onder kolommen worden afgedrukt, en een voettekst die Word in een tabel zette staat onderaan de pagina.
- **Verborgen tekst is verborgen**, kaders houden hun randen en achtergrond over hun volle hoogte, bedragen lijnen uit op een decimale tab, en dubbele, gestreepte en gestippelde randen worden getekend zoals Word ze tekent.

## Werkmappen, afgedrukt zoals Excel ze afdrukt

- **Pagina's worden gesneden en geordend zoals in Excel**: kolommen en rijen worden afgedrukt op de maten van Excel, een breed blad eerst naar beneden en dan naar rechts, er wordt geen lege pagina afgedrukt, en teruglopende tekst heeft de regelafstand van Excel. Een blad dat op extra pagina's terechtkwam, heeft nu evenveel pagina's als in Excel.
- **Elk blad staat in de pdf van een werkmap**, getallen en datums zijn die van je regio, en gedraaide tekst in een cel wordt afgedrukt.

## Presentaties en grafieken

- **Grafieken zien eruit zoals in Office**: tekengebied, titel, legenda, assen en labels van cirkeldiagrammen waar Office ze zet, en de delen van een grafiek zonder eigen titel genoemd zoals Office ze noemt.
- **Dia's** houden hun regels waar PowerPoint ze heeft, en een pdf laat verborgen dia's weg.

## Opslaan bewaart meer

Wat de editor niet kent, blijft bij het opslaan bewaard: van de 6624 eigenschappen van de Office-formaten, één voor één geprobeerd, komt 98 % terug. Verborgen vormen, secties van een presentatie, onderstrepings- en randstijlen blijven; dia's die niemand bewerkte worden opgeslagen zoals ze waren; en een OpenDocument-bestand verandert alleen waar het bewerkt is.

## Lettertypen

Georgia, Century Gothic, Verdana, Tahoma, Segoe UI en andere Office-lettertypen hebben vrije vervangers met dezelfde regelhoogtes, zodat pagina's breken zoals in Office waar die lettertypen niet geïnstalleerd zijn. Arabisch wordt getekend ook als de computer geen Arabisch lettertype heeft. En een werkmap met tabs in haar cellen toont sommige letters met accenten niet meer verkeerd waar Arial niet geïnstalleerd is.

[Wat vandaag werkt](../main/status.md) somt op wat gebouwd is, wat half gebouwd is en waar nog niet aan begonnen is, en [de roadmap](/en/develop/roadmap/), in het Engels, zegt wat er hierna komt.

## Laat het ons weten

Elke melding telt. De nuttigste is een document dat verkeerd uitkomt, als bijlage bij je bericht, samen met de uitvoer van `libera --diagnose`. [Feedback](../feedback.md) zegt hoe je ons bereikt.

*Abilian*
