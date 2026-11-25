---
date: 2026-11-25
description: Libera Suite lays out Word documents much closer to Word, from 69.8 to 84.6 out of 100 on our test documents, and keeps far more of what is in a file when it saves.
---

# The same page as Word, and the same file after a save

You send a letter made in Word to someone who uses Libera Suite. Does it still fit on one page? Is the address still where the envelope's window is? And when they change a date and send it back, is everything else still in the file?

Two good questions, and we now measure both.

- **On the page:** thirty test documents, each compared with the PDF Word makes of it. The score went from **69.8 to 84.6 out of 100**. All thirty have the right number of pages.
- **In the file:** 6,624 properties of Word, PowerPoint and Excel files, saved and looked for one by one. **6,484 of them are kept, 98 %**, including all 1,065 that we try on charts.

[See the pages before and after](../develop/fidelity/gallery.md){ .md-button .md-button--primary }

!!! note "Work in progress"

    This is work in progress. We are progressing steadily: each step is measured, then protected by the tests. The improvements below will be in Libera Suite 0.8. More will follow.

## On the page

| Word | Before | Now |
|---|---|---|
| [![A letter, by Word](../develop/fidelity/s06-word.webp)](../develop/fidelity/s06-word.webp) | [![The letter before](../develop/fidelity/s06-before.webp)](../develop/fidelity/s06-before.webp) | [![The letter now](../develop/fidelity/s06-after.webp)](../develop/fidelity/s06-after.webp) |

- **A one-page letter stays on one page**, the address and the date where Word puts them.
- **Amounts line up** on their decimal separators, in quotes, invoices and budgets.
- **Text is hyphenated**, in English, French, German, Spanish, Italian and Dutch, when the document asks for it.
- **Letters are kerned**, as Word's documents have asked by default since 2023, so lines break where Word breaks them. Slides are kerned too.
- **Columns are balanced**: they end where Word's do, a heading stays with its text and a photograph with its caption.
- **Two-sided reports keep their blank pages**, so that odd pages stay on the front of the sheet.
- **Hidden text is hidden**, the answers of a worksheet for example.

When we were not sure of one of Word's rules, we asked Word: sixty-one small documents, one question each, and its answers became ours.

## In the file

The rule is that **a save loses nothing**. To hold ourselves to it, we went through the standard that defines Word's, PowerPoint's and Excel's files, and now try 6,624 properties and values, one at a time. A great deal more comes through a save than before:

- **Charts** that you do not change are kept as they were, bubble and 3D charts included, with their workbooks and colours.
- **Every border and underline style**, from double and dotted to wavy.
- **Hidden shapes, pictures and table rows.**
- **Sections, transitions and effects** of a slide deck.
- **Reading aids** above Japanese and Chinese text, soft hyphens and symbols.
- **TIFF pictures and embedded workbooks**, as they were.
- **The fonts embedded in a document**, with the details of styles, themes and settings.

What the editor does not know, it now holds on to and writes back. The tests run with the rest of our suite, so what is kept today is kept tomorrow.

## What comes next

Next, we will add more documents, in more languages. Slide decks and workbooks will be compared with PowerPoint and Excel. OpenDocument files will go through the same tests. Charts, SmartArt and animations are on the list too. We will publish the new numbers as they come.

The thirty documents and the page comparison tool come from [ElixirOffice](https://github.com/leag1234/elixiroffice), another suite built on Euro-Office; thank you to the authors. [Fidelity to Word](../develop/fidelity/index.md) explains how the measure works.
