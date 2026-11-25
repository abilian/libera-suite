---
date: 2026-11-25
description: "We take compatibility with Microsoft Office seriously: every version of Libera Suite is compared with Word, page by page, and checked for what it keeps when it saves."
---

# How we ensure compatibility with Microsoft Office

You send a letter made in Word to someone who uses Libera Suite. It should still fit on one page. And when they change a date and send it back, everything else should still be there.

We take that seriously, so we measure it.

## The same page

We compare our pages with those Word makes of the same documents. On our thirty test documents the score went from **69.8 to 84.6 out of 100**. All thirty now have the right number of pages.

| Word | Before | Now |
|---|---|---|
| [![A letter, by Word](../develop/fidelity/s06-word.webp)](../develop/fidelity/s06-word.webp) | [![The letter before](../develop/fidelity/s06-before.webp)](../develop/fidelity/s06-before.webp) | [![The letter now](../develop/fidelity/s06-after.webp)](../develop/fidelity/s06-after.webp) |

Lines, columns, amounts, page numbers and blank pages are now much closer to where Word puts them. Text is hyphenated in six languages, and letters are kerned.

[See the pages before and after](../develop/fidelity/gallery.md){ .md-button .md-button--primary }

## The same file

Our rule is that **saving a document loses nothing**. We went through the standard that defines Word, PowerPoint and Excel files, and test 6,624 properties one by one: **98 % are kept**. Charts, borders, hidden objects, transitions, embedded fonts and workbooks come through a save much better than before. What the editor does not know, it now holds on to.

## And we go on

This is work in progress. We are progressing steadily. The tests run on every change, which protects what has been gained. These improvements will be in Libera Suite 0.8. More will follow.

[Fidelity to Word](../develop/fidelity/index.md) explains how we measure.
