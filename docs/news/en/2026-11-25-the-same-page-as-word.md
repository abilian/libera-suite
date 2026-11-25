---
date: 2026-11-25
description: "What happens to your Microsoft Office documents in Libera Suite: how we make sure that their pages look the same and that a save keeps everything."
---

# How we ensure compatibility with Microsoft Office

If you are thinking of leaving Microsoft Office, you probably have one question: what will happen to my documents? You have years of them, plus all those that other people will go on sending you.

Opening the file is the easy part. The rest matters more. Does the page, the slide or the sheet look the way its author left it? And when you save it and send it back, is everything still there?

Here is how we make sure, starting with one blank space.

## The space above the date

A neighbourhood association writes to its town hall. In Word, the letter fits on one page. In Libera Suite 0.7, it takes two.

The culprit is a blank space above the date. The letter asks for that space, but Word leaves it out: the only thing before the date is the address, which sits in a frame, and in that case Word starts the text at the top of the page. Nothing in the file says so. You have to know.

| Word | Before | Now |
|---|---|---|
| [![A letter, by Word](../develop/fidelity/s06-word.webp)](../develop/fidelity/s06-word.webp) | [![The letter before](../develop/fidelity/s06-before.webp)](../develop/fidelity/s06-before.webp) | [![The letter now](../develop/fidelity/s06-after.webp)](../develop/fidelity/s06-after.webp) |

Now we know, so in version 0.8 the letter is back on one page. Compatibility is mostly this: a long list of habits that Word, Excel and PowerPoint have picked up over the years, which everybody's documents have come to depend on.

## One question at a time

A rule guessed from one letter may be wrong for the next. So we write tiny documents that put a single question to Word. Does it matter where the frame is on the page? Does an older document follow the same rule? Word opens each one and prints it, which gives us the answer.

We began with Word. We have asked it sixty-one questions so far, and four of our guesses turned out to be wrong. Twenty-four of the questions were about when Word adds a blank page. On all twenty-four, our pages are now the same as Word's.

## Keeping score

Thirty longer documents (letters, quotes, CVs, newsletters, reports) go through both Word and Libera Suite, and a program compares the results page by page. At the start of the week we had **69.8 out of 100**. Today we have **84.6**. Every document has the right number of pages. Presentations and workbooks go through the same comparison with PowerPoint and Excel, each with a score of its own. Of twenty-four presentations, twelve are already closer to PowerPoint than they were.

We also look at the pages ourselves. One fix this week, which stopped a worksheet from printing the answers its author had hidden, was worth a hundredth of a point. Ask a teacher what it was worth.

[See more pages, before and after](../develop/fidelity/gallery.md){ .md-button .md-button--primary }

## Saving without loss

A wrong page is easy to spot. Something missing from a file isn't, whether it is a border in Word, a row height in Excel or a transition in PowerPoint. Presentations can be divided into sections, for example, but none of our test presentations had any, so none could tell us that saving dropped them.

That taught us not to rely on the documents we happen to have. We went to the standard that defines Word, PowerPoint and Excel files and drew up a list of what a document can contain: 6,624 properties and values so far. We now try every one of them, to see whether it is still there after a save. **98 %** of them are. The goal is all of them. Sections, of course, are kept too.

## The next steps

There is plenty left to do, but the work is moving fast. These improvements will be in Libera Suite 0.8. We have also just written 180 new test documents in nine languages, presentations and spreadsheets included, to find out what to improve after that.

You can help: if a document of yours looks different here than it does in Office, [send it to us](../feedback.md). For the details of how we measure, see [Fidelity to Word](../develop/fidelity/index.md).
