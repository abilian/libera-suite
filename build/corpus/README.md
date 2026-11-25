# The corpus made for the fidelity measure

180 documents, 60 each of Word, PowerPoint and Excel, invented and CC0. `notes/28-measuring-fidelity.md` says what is measured; this says what with. The documents are not in git: `uv run build/corpus/make.py` makes them, the same bytes everywhere, and checks each against `manifest.csv`.

## Principles

1. **Chosen before looking.** The axes in `design.py` are what people make and what the applications offer, and not what we got wrong. A document is a choice on each axis, drawn by a seed; nobody picks one because it scores well or badly.
2. **Varied by construction.** Each document is the candidate that shows the most pairs of values no earlier one showed. Thirty documents have every value, and 70 to 83 % of all pairs.
3. **Three sets.** `open` (30) is looked at. `check` (15) is scored, and looked at only when it gets worse. `held` (15) is never looked at, and scored at a release. What gains on `open` alone was learned, not fixed.
4. **The same fonts on both sides.** Arial, Times New Roman, Georgia, Verdana and Trebuchet MS, which macOS has and Office and Libera Suite load from the same files. What a missing font does is another question.
5. **Languages are written, not filled in.** Nine of them, one from right to left, two in other alphabets. Each has its own sentences, so that lines and hyphens fall as they do in it.
6. **What a document says it has, it has.** `shown.py` looks for each choice in the XML before the manifest is written.
7. **Nothing moves.** No date of today, no link that is followed, no chance but the seed's. Versions of the libraries are pinned, dates and compression set.
8. **Nobody's.** No person, no brand, no picture but those `images.py` draws.
9. **One page or thirty slides is one voice.** Documents are short, and a document gives at most ten units to the measure.
10. **Kinds are never added up.** A score is of one kind and one set.
11. **The measure comes first.** References, then a report of every set, then fixes. What is seen while making the documents is written below and waits.

## What it is not

- **Written by Office.** python-docx, python-pptx and XlsxWriter write what Office reads, and not all that Office writes. The public corpus (`notes/experiments/fidelity-corpus`) has that, and stays the check that this one is worth something.
- **What people write.** The text is plain and the layouts few; the two corpora are read side by side.
- **Independent, between its sets.** The three come from the same generator: `held` tells what was learned of these documents, and the public corpus what was learned of these kinds of document.
- Equations, SmartArt, animations, tracked changes, pivot tables, Japanese and Chinese: not there.

## Using it

```sh
uv run build/corpus/make.py                                         # the documents
# Office for Windows's PDFs: notes/experiments/fidelity-corpus/README.md
python notes/experiments/fidelity-corpus/score.py docx --made       # and --check, --held
```

After a change to the generator: `uv run build/corpus/make.py --manifest`, and every reference made again. So it changes seldom, and by adding.

**The references are Office for Windows's** (the owner's decision, 2026-11-25): most documents are made and read there. Office for Mac agrees with it in decks (99.9) and in Word but for hyphenation (95); no two Excels agree (33), so workbooks are not scored by pixels (`notes/30-first-report.md`).

## Seen while making it

- A heading turned by 45° in a filled cell is in the PDF and not seen: the fill covers it (`xo03`).
- Columns go from left to right in an Arabic section, and Word's from right to left (`do06`).
- Arabic in our PDFs cannot be searched or copied: the letters come out reversed, and some are others (`do06`, `do16`). Word's come out as they should.
