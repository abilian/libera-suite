# Fidelity to Word

A document made in Word should look the same in Libera Suite: the same lines on the same pages, the address where the envelope's window is, the amounts in a column. We measure how close we are, and look at what differs.

**The score was 69.8 out of 100 on 23 November 2026, and is 84.6 today**, 25 November. All thirty documents have the right number of pages, where twenty-five did. [See the pages before and after](gallery.md). These changes will be in Libera Suite 0.8.

!!! note "Work in progress"

    This is work in progress, and we are progressing steadily. The numbers and the pictures on these pages are of 25 November 2026, and will be updated as the work goes on.

## What is measured

Thirty documents in French: worksheets and syllabuses, letters, quotes, CVs and newsletters, reports and notices from town halls and ministries. They come from [ElixirOffice](https://github.com/leag1234/elixiroffice), another suite built on Euro-Office, whose authors chose them for the features that go wrong. Twenty-four were made for the purpose and six are public.

Word for Mac saves each as a PDF, once, and those are the references. Libera Suite makes its own PDF of each, and ElixirOffice's tool compares the two page by page. A page's score is how alike the two pictures are, a document loses 25 points for every page too many or too few, and the score is the average over the thirty. Using the same documents and the same tool does not make the numbers comparable: ElixirOffice's references come from Word for the web, ours from Word for Mac.

## What changed

| Document | Before | Now |
|---|---:|---:|
| [An activity report](gallery.md#s07) | 0 | 83.8 |
| [A letter](gallery.md#s06) | 0 | 81.9 |
| [A CV](gallery.md#s08) | 5.5 | 80.5 |
| [A newsletter](gallery.md#s04) | 49.9 | 96.5 |
| [A notice with a footer](gallery.md#a10) | 54.6 | 99.7 |
| [A budget report with charts](gallery.md#a08) | 36.5 | 73.2 |
| [A service note](gallery.md#a03) | 68.2 | 98.8 |
| A reading sheet | 71.9 | 83.8 |
| The minutes of a meeting | 70.3 | 77.7 |
| [A quote](gallery.md#s01) | 93.6 | 98.0 |
| [An annual report](gallery.md#a06) | 69.2 | 72.3 |
| A science test | 87.0 | 89.8 |
| [Statutes](gallery.md#s03) | 51.0 | 53.4 |
| Guidance on labour inspection | 76.0 | 78.4 |
| [A membership form](gallery.md#s10) | 83.8 | 84.9 |
| [A worksheet](gallery.md#t01) | 90.7 | 91.8 |

Of the other fourteen, nine gained up to two points and five kept their scores. None went down.

## Reading the score

The score shows where to look, and the pages themselves have the last word: we look at both. It compares pictures, so a document can read perfectly well and be well under 100; and since some of Word's fonts cannot be shipped with free software, and a font with the same widths or a lookalike stands in for them, 100 is not the aim. It is also the score of these thirty documents, and the next step is to add many more, slide decks and workbooks among them.

## Asking Word

A rule guessed from one document is often wrong. So when a document showed us something, we wrote small ones that ask Word one question each: sixty-one so far. Does Word drop the space under a frame placed by the margin too? In a later section? In a document from Word 2010? Its answers corrected four of our guesses, and gave us the rule for blank pages, which now gives the same pages as Word for all twenty-four documents that ask about it.

## What a save keeps

The same page is half of it; the other half is the same file. A second set of tests saves 6,624 properties and values that the standard allows in Word, PowerPoint and Excel files, and looks for each in what was saved: **6,484 are kept, 98 %**, and the suite checks them at every change. We also open 84 real documents and save them, to compare the two files part by part.

## What comes next

- Charts: the placing of labels and legends.
- The finer points of columns, hyphenation and decimal tabs.
- More documents, in more languages, and slide decks and workbooks.
- OpenDocument files, for what a save keeps.

## How to run it

```sh
lb fidelity references          # Word for Mac makes the references; Word must be closed
lb fidelity --ref DIR           # convert the thirty documents and compare
```

The first drives Word, so it needs a Mac with Word on it, and takes about ten minutes. Compare scores made with the same references and the same fonts only: with the fonts Libera Suite ships and none of the machine's, the first score was 65.8 instead of 69.8.
