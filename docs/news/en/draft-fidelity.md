---
date: 2026-11-25
description: How we measure whether Libera Suite shows a Word document as Word does, and whether saving one loses anything; what we found, and what is left.
---

# The same page as Word, and the same file after a save

You send a letter made in Word to someone who uses Libera Suite. Does it still fit on one page? Is the address still where the envelope's window is? And when they change a date and send it back, is everything else still in the file?

Those are two questions, and we now measure both. For the first, we took thirty documents, had Word make a PDF of each, and compared those with ours. The score went from **69.8 out of 100** to **81.2** in a day, and to **84.6** by the end of the next round. Every document now has the right number of pages, where five had been wrong. For the second, we save documents that hold **6,624 properties** between them, each on a paragraph, a shape or a cell of its own, and look for each in what was saved. All but **140** are kept.

[See the pages before and after](../develop/fidelity/gallery.md){ .md-button .md-button--primary }

The gallery shows the pages at 81.2. These changes will be in Libera Suite 0.8.

## On the page

Most of what was wrong was not subtle.

| Word | Before | After |
|---|---|---|
| [![A letter, by Word](../develop/fidelity/s06-word.webp)](../develop/fidelity/s06-word.webp) | [![The letter before](../develop/fidelity/s06-before.webp)](../develop/fidelity/s06-before.webp) | [![The letter after](../develop/fidelity/s06-after.webp)](../develop/fidelity/s06-after.webp) |

- **A one-page letter ran to two**, because of a space that Word drops and we did not.
- **The amounts in a quote were not aligned.** The editor had never had decimal tabs.
- **A page number was at the top of the page** instead of the bottom.
- **Nothing was hyphenated.** The editor could do it all along, but we did not ship the data it needs. It now works in English, French, German, Spanish, Italian and Dutch.
- **A worksheet printed the answers** that the author had hidden.
- **Pictures in a newsletter were in the wrong columns.**
- **A report for two-sided printing lost its blank pages**, so that chapters started on the back of a sheet.

- **Letters were not kerned**, as Word's documents have asked by default since 2023, so some lines broke elsewhere. Slides are kerned too: of the 24 decks we compare with PowerPoint, 12 are closer and none is visibly farther.

## A number, and a pair of eyes

A score is a good way to find where to look, but a poor judge of what matters. Hiding the worksheet's answers was worth a hundredth of a point. And twice, a change that raised the score had made something worse on a page: the lines of an address box, spread apart; the paragraph that holds a picture, forgotten. We found the first by looking, and the second by asking Word.

Guessing a rule from a single document is the other trap. So we wrote sixty-one small documents, each asking Word one question, and changed four of our guesses after reading the answers.

The thirty documents were also looked at page by page for two days, so a better score on them was to be expected. On eight public Word documents that nobody had looked at, the same work gained nothing: 68.6 before, 67.8 after. Eight is too few to say that it got worse, but what we fixed was mostly those thirty documents. A larger set, some of it kept aside unseen, is the next step for this measure.

## After a save

A page that looks wrong can be seen. What a save drops usually cannot: the person who saved the document is not told, nor is the one who receives it. So the rule is that **a save loses nothing**, in any document, and whatever is lost is a fault to fix.

The editor drops what it does not read. We found the first losses by accident, then compared 84 documents with their saved copies, and that was not enough: a deck's sections were lost in every deck that has them, and none of ours had any. So we went by the schema of the standard behind Word's, PowerPoint's and Excel's files instead, and tried one property at a time. Of the first 4,666, **1,129 properties did not come back as they were**; some of those turned out to be the same thing said another way, and the rest were losses. Among them:

- **Hidden shapes and pictures were deleted**, in slide decks and in Word documents.
- **The text under a reading aid was gone**, as in Japanese, where small characters above a word say how it is read.
- **Every double, dotted or wavy border became a single line**, and so did every kind of underline.
- **A bubble chart became a scatter chart**, and a 3D area chart went flat.
- **A deck lost its sections**, and thirteen kinds of transition became a fade.
- **TIFF pictures came back as JPEG**, and hidden rows of a Word table were no longer hidden.
- **Some documents could not be saved at all**, or crashed the converter when they were opened.

All of these are fixed. Where the editor does not know a property, it now carries it along and writes it back, for as long as nobody changes what it belongs to. The test suite tries all 6,624, so a loss that comes back fails it. It also makes an edit, takes it back and saves, and checks that the rest of the file is as it would have been with no edit.

Keeping something is not the same as showing it. Reading aids, double borders and fancy underlines stay in the file, and are not yet drawn as Word draws them.

## What is left

On the page, pie charts still have labels that overlap their legends, and some fonts come with Word and cannot come with us. Thirty documents, all in French, are only a start.

In the file, a chart that you change is still written as the editor understands it, so a bubble chart whose title is edited becomes points. SmartArt, animations, pivot tables and Microsoft's own extensions have not been tried this way yet, and neither have LibreOffice's formats. The 140 that are lost are mostly rare: effects nested in effects, filters by icon, the sheet that was in front. They are listed, and we mean to empty the list.

The thirty documents and the page comparison tool come from [ElixirOffice](https://github.com/leag1234/elixiroffice), another suite built on Euro-Office; thank you to the authors. [Fidelity to Word](../develop/fidelity/index.md) explains how the pages are measured and what the score does not say.
