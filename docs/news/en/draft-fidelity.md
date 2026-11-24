---
date: 2026-11-24
description: How we measure whether Libera Suite lays out a Word document as Word does, what we found, and how the score went from 69.8 to 81.2 out of 100.
---

# The same page as Word: measuring fidelity

You send a letter made in Word to someone who uses Libera Suite. Does it still fit on one page? Is the address still where the envelope's window is? Are the amounts in the quote still in a column?

We wanted to answer that with something better than an impression, so we took thirty documents, had Word make a PDF of each, and compared those with ours. The first score was **69.8 out of 100**. A day later it was **81.2**. Every document now had the right number of pages, where five had been wrong before.

[See the pages before and after](../develop/fidelity/gallery.md){ .md-button .md-button--primary }

These changes will be in Libera Suite 0.8.

## What we found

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

## A number, and a pair of eyes

A score is a good way to find where to look, but a poor judge of what matters. Hiding the worksheet's answers was worth a hundredth of a point. And twice, a change that raised the score had made something worse on a page: the lines of an address box, spread apart; the paragraph that holds a picture, forgotten. We found the first by looking, and the second by asking Word.

Guessing a rule from a single document is the other trap. So we wrote sixty-one small documents, each asking Word one question, and changed four of our guesses after reading the answers.

## What is left

Pie charts still have labels that overlap their legends. Columns can still separate a photograph from its caption. Some fonts come with Word and cannot come with us. And thirty documents, all in French, are only a start: the next ones will find other things.

The documents and the comparison tool come from [ElixirOffice](https://github.com/leag1234/elixiroffice), another suite built on Euro-Office; thank you to the authors. [Fidelity to Word](../develop/fidelity/index.md) explains how the measure works and what it does not say.
