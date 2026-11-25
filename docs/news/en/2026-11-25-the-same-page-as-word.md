---
date: 2026-11-25
description: "Compatibility with Microsoft Office is measured, not promised: how we compare our pages with Word's, ask Word about its own rules, and check that a saved file loses nothing."
---

# How we ensure compatibility with Microsoft Office

An association writes to its town hall. The letter was made in Word: the address sits where the envelope's window will be, the date is on the right, and everything fits on one page. A colleague opens it in Libera Suite, changes a date, saves it, and sends it back.

Two things must not happen. The letter must not spill onto a second page. Nothing in it may disappear unnoticed. Those are small things, until the letter is yours. We take them seriously, so we measure them.

## Measuring page layout

Word makes a PDF of each of our test documents: letters, quotes, newsletters, CVs, reports. Libera Suite makes its own. A program lays one over the other, page by page, and gives a score. On thirty documents that score has gone from **69.8 to 84.6 out of 100**. All thirty have the right number of pages.

| Word | Before | Now |
|---|---|---|
| [![A letter, by Word](../develop/fidelity/s06-word.webp)](../develop/fidelity/s06-word.webp) | [![The letter before](../develop/fidelity/s06-before.webp)](../develop/fidelity/s06-before.webp) | [![The letter now](../develop/fidelity/s06-after.webp)](../develop/fidelity/s06-after.webp) |

The number tells us where to look. Then we look, because a score does not know what matters. When a worksheet's hidden answers stopped being printed, the score moved by a hundredth of a point. A teacher would call that the most important fix of the day.

[See more pages, before and after](../develop/fidelity/gallery.md){ .md-button .md-button--primary }

## Working out Word's rules

Much of what Word does is written nowhere. How much space does it leave above a paragraph that follows a frame? When does it slip in a blank page, so that a chapter opens on the right? One document suggests an answer, often the wrong one.

So we ask. We wrote sixty-one tiny documents, each putting one question to Word, and read the answers in what it printed. Several of our guesses had to change. Amounts now line up on their decimal points, words are hyphenated in six languages, letters are kerned, and newsletter columns end where Word ends them.

## Saving without losing anything

A page that looks wrong gets noticed. What disappears from a file does not: a transition, a border style, the workbook behind a chart. Our rule is therefore simple: **a save loses nothing**.

To test it, we took the standard that describes Word, PowerPoint and Excel files and turned it into 6,624 little experiments. Each puts one thing in a file, saves it, and checks that it is still there. **98 % of them pass**. They run again whenever we change the engine. What the editor has no use for, it now keeps safe and puts back.

## What comes next

This is work in progress. We are progressing steadily. We have just written 180 new test documents, in nine languages, for texts, slides and spreadsheets alike. They will show us the next things to improve.

All of this will be in Libera Suite 0.8. If one of your documents does not look as it should, [send it to us](../feedback.md): that is the best test of all.

[Fidelity to Word](../develop/fidelity/index.md) has the details of the measure.
