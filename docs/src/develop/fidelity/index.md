# Fidelity to Word

A document made in Word should look the same in Libera Suite: the same lines on the same pages, the address where the envelope's window is, the amounts in a column. We measure how close we are, and look at what differs.

**On 23 November 2026 the score was 69.8 out of 100. The next day it was 81.2**, and no document had the wrong number of pages; five of the thirty did before. [See the pages before and after](gallery.md). These changes will be in Libera Suite 0.8.

## What is measured

Thirty documents in French: worksheets and syllabuses, letters, quotes, CVs and newsletters, reports and notices from town halls and ministries. They come from [ElixirOffice](https://github.com/leag1234/elixiroffice), another suite built on Euro-Office, whose authors chose them for the features that go wrong. Twenty-four were made for the purpose and six are public.

Word for Mac saves each as a PDF, once, and those are the references. Libera Suite makes its own PDF of each, and ElixirOffice's tool compares the two page by page. A page's score is how alike the two pictures are, a document loses 25 points for every page too many or too few, and the score is the average over the thirty. Using the same documents and the same tool does not make the numbers comparable: ElixirOffice's references come from Word for the web, ours from Word for Mac.

## What changed

| Document | Before | After |
|---|---:|---:|
| [An activity report](gallery.md#s07) | 0 | 82.6 |
| [A letter](gallery.md#s06) | 0 | 81.9 |
| [A CV](gallery.md#s08) | 5.5 | 80.5 |
| [A notice with a footer](gallery.md#a10) | 54.6 | 99.7 |
| [A budget report with charts](gallery.md#a08) | 36.5 | 73.2 |
| [A newsletter](gallery.md#s04) | 49.9 | 59.1 |
| [A quote](gallery.md#s01) | 93.6 | 97.5 |
| [Statutes](gallery.md#s03) | 51.0 | 53.1 |
| [An annual report](gallery.md#a06) | 69.2 | 70.9 |
| A school syllabus | 61.1 | 61.8 |
| [A membership form](gallery.md#s10) | 83.8 | 84.2 |
| [A worksheet](gallery.md#t01) | 90.7 | 91.0 |

The other eighteen kept their scores. None went down.

## What the score does not say

**It is not a percentage of what works.** A page whose every line is a hair lower scores badly and reads perfectly well. A worksheet that prints its answers loses almost nothing: hiding them was worth 0.01 point, and mattered more to a teacher than most of the rest. So we look at the pages as well as the number, and twice the number went up while something had got worse.

**A hundred is not the aim.** Word brings fonts that cannot be shipped with free software. Where a document asks for one, Libera Suite uses a font with the same widths if there is one, and a lookalike otherwise, and the pictures differ. In one place we differ on purpose, and the [gallery](gallery.md#s01) says which.

**Thirty documents are few**, all in French, none of them a spreadsheet or a slide show. They tell us where to look, not how the next document will fare.

## Asking Word

A rule guessed from one document is often wrong. So when a document showed us something, we wrote small ones that ask Word one question each: sixty-one so far. Does Word drop the space under a frame placed by the margin too? In a later section? In a document from Word 2010? Its answers corrected four of our guesses, and gave us the rule for blank pages, which now gives the same pages as Word for all twenty-four documents that ask about it.

## What still differs

- Charts: the labels and the legend of a pie chart can overlap.
- Columns: while columns are balanced, a heading or a picture is not kept with what follows it.
- Hyphenation: some words break at other places than in Word.
- A decimal tab takes the decimal separator of the text's language, and Word takes the computer's.

## How to run it

```sh
lb fidelity references          # Word for Mac makes the references; Word must be closed
lb fidelity --ref DIR           # convert the thirty documents and compare
```

The first drives Word, so it needs a Mac with Word on it, and takes about ten minutes. Compare scores made with the same references and the same fonts only: with the fonts Libera Suite ships and none of the machine's, the first score was 65.8 instead of 69.8.
