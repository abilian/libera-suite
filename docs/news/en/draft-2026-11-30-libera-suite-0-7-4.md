---
date: 2026-11-30
description: Libera Suite 0.7.4 makes fillable PDF forms in Libera Words, hyphenates, and prints documents, decks and workbooks much closer to Office, measured against Office itself.
---

# Libera Suite 0.7.4: forms, hyphenation, and pages that match Office

Libera Suite 0.7.4 is out. It makes fillable PDF forms, hyphenates in six languages, and above all lays out and prints documents from Word, Excel and PowerPoint much more as Office does. Each fix was measured against Office for Windows, on documents we made and on documents found in the wild, as [the same page as Word](2026-11-25-the-same-page-as-word.md) told.

[Install Libera Suite](../main/install.md){ .md-button .md-button--primary }

## New

- **Fillable PDF forms, made in Libera Words.** **File > New > Form**, or *Form* in the start window, opens a blank form with a **Forms** tab: text fields, lists, checkboxes, radio buttons, pictures and more. It saves as a PDF whose fields any PDF reader can fill in. A form made in Libera Suite or Euro-Office opens to be filled in, with **Next Field** and **Clear Fields**; **File > Edit Form** changes it. [Work with documents](../guide/documents.md#forms) has the detail.
- **Hyphenation.** **Layout > Hyphenation** now works in Libera Words, in English, French, German, Spanish, Italian and Dutch, and a document that asks for it is shown and printed hyphenated, in columns as often as Word does.

## Word documents

- **Pages break where Word breaks them** in more documents: balanced columns end where Word's do, odd pages stay on the front of the sheet, letters are kerned as Word kerns them, and bulleted lists are as tall as Word's.
- **Pictures and text boxes stay with their paragraphs** in columns, footnotes under columns are printed, and a footer Word placed in a table is at the bottom of the page.
- **Hidden text is hidden**, frames keep their borders and backgrounds at their full height, amounts align on a decimal tab, and double, dashed and dotted borders are drawn as Word draws them.

## Workbooks, printed as Excel prints them

- **Pages are cut and ordered as in Excel**: columns and rows print at Excel's sizes, a wide sheet prints down then across, no blank page is printed, and wrapped text is spaced as Excel spaces it. A sheet that ran onto extra pages now has Excel's count.
- **Every sheet is in a workbook's PDF**, numbers and dates are your region's, and text turned in a cell is printed.

## Decks and charts

- **Charts look as in Office**: plot, title, legend, axes and pie labels where Office puts them, and a chart's untitled parts named as Office names them.
- **Slides** keep their lines where PowerPoint has them, and a PDF leaves hidden slides out.

## Saving keeps more

What the editor does not know is kept when you save: of 6,624 properties of the Office formats, tried one by one, 98 % come back. Hidden shapes, deck sections, underline styles and border styles stay; slides nobody edited are saved as they were; and an OpenDocument file changes only where it was edited.

## Fonts

Georgia, Century Gothic, Verdana, Tahoma, Segoe UI and other Office fonts have free stand-ins with the same line heights, so pages break as in Office where those fonts are not installed. Arabic is drawn where the machine has no Arabic font. And a workbook with tabs in its cells no longer shows some accented letters wrongly where Arial is not installed.

[What works today](../main/status.md) lists what is built, what is half-built and what is not started yet, and [the roadmap](../develop/roadmap.md) says what comes next.

## Tell us

Every report counts. The most useful one is a document that comes out wrong, attached to your message with the output of `libera --diagnose`. [Feedback](../feedback.md) says how to reach us.

*Abilian*
