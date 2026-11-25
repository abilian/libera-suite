"""Whether a document has what its choice says: read in its XML, not assumed."""

from __future__ import annotations

import io
import re
import zipfile

SHOWN = {
    "docx": {
        "paper=a4-landscape": 'w:orient="landscape"',
        "columns=two": 'w:num="2"',
        "columns=three": 'w:num="3"',
        "head=numbered": 'instr="PAGE"',
        "head=first-differs": "<w:titlePg",
        "head=odd-even": "<w:evenAndOddHeaders",
        "list=bullets": 'w:val="ListBullet"',
        "list=numbers": 'w:val="ListNumber"',
        "list=levels": 'w:val="ListBullet2"',
        "table=grid": "<w:tbl>",
        "table=merged": "<w:vMerge",
        "table=amounts": 'w:val="decimal"',
        "table=long": "<w:tblHeader",
        "picture=inline": "<wp:inline",
        "picture=left": "<wp:align>left<",
        "picture=right": "<wp:align>right<",
        "picture=box": "<wps:txbx>",
        "text=justified": 'w:jc w:val="both"',
        "text=hyphenated": "<w:autoHyphenation",
        "lines=wide": 'w:line="360"',
        "lines=exact": 'w:lineRule="exact"',
        "detail=link": "<w:hyperlink",
        "detail=drop-cap": "w:dropCap",
        "detail=leaders": 'w:leader="dot"',
        "detail=page-border": "<w:pgBorders",
        "detail=characters": "<w:smallCaps",
        "detail=footnotes": "<w:footnoteReference",
        "detail=shading": "<w:pBdr",
        "language=arabic": "<w:bidi",
    },
    "pptx": {
        "ground=gradient": "<p:bgPr><a:gradFill",
        "ground=dark": "<p:bgPr><a:solidFill",
        "ground=picture": 'a:alpha val="60000"',
        "list=bullets": "<a:buChar",
        "list=levels": 'lvl="1"',
        "list=numbers": "<a:buAutoNum",
        "table=plain": "<a:tbl>",
        "table=merged": "rowSpan",
        "table=banded": 'bandRow="1"',
        "chart=column": 'c:barDir val="col"',
        "chart=stacked": 'c:grouping val="stacked"',
        "chart=bar": 'c:barDir val="bar"',
        "chart=line": "<c:lineChart",
        "chart=pie": "<c:pieChart",
        "chart=scatter": "<c:scatterChart",
        "chart=doughnut": "<c:doughnutChart",
        "shapes=flow": "bentConnector",
        "shapes=rotated": 'rot="',
        "shapes=group": "<p:grpSp>",
        "shapes=outline": "<a:prstDash",
        "shapes=shadow": 'prst="roundRect"',
        "picture=whole": "<p:pic>",
        "picture=cropped": "<a:srcRect",
        "text=middle": 'anchor="ctr"',
        "text=columns": 'numCol="2"',
        "text=upright": 'vert="vert270"',
        "text=spaced": "<a:lnSpc>",
        "extra=notes": "<p:notes ",
        "extra=link": "<a:hlinkClick",
        "extra=hidden-slide": 'show="0"',
        "language=arabic": 'rtl="1"',
    },
    "xlsx": {
        "paper=a4-landscape": 'orientation="landscape"',
        "fit=one-wide": 'fitToHeight="0"',
        "fit=scaled": 'scale="80"',
        "numbers=thousands": "#,##0.00",
        "numbers=currency": "€",
        "numbers=percent": "0.0%",
        "numbers=dates": "dd/mm/yyyy",
        "formulas=sums": "<f>B4+C4",
        "formulas=conditions": "<f>IF(",
        "formulas=lookups": "<f>VLOOKUP(",
        "formulas=other-sheet": "<f>B4*",
        "cells=merged": "<mergeCell ",
        "cells=wrapped": 'wrapText="1"',
        "cells=turned": 'textRotation="45"',
        "lines=thin": 'style="thin"',
        "lines=mixed": 'style="medium"',
        "lines=filled": "FFF3EFE4",
        "chart=column": "<c:barChart",
        "chart=line": "<c:lineChart",
        "chart=pie": "<c:pieChart",
        "rule=bar": "<dataBar",
        "rule=scale": "<colorScale",
        "rule=values": 'type="cellIs"',
        "print=titles": "_xlnm.Print_Titles",
        "print=area": "_xlnm.Print_Area",
        "print=heads": "<oddFooter",
        "view=frozen": 'state="frozen"',
        "view=filter": "<autoFilter",
        "view=hidden": 'hidden="1"',
        "language=arabic": 'rightToLeft="1"',
    },
}


def missing(kind: str, choice: dict[str, str], data: bytes) -> list[str]:
    with zipfile.ZipFile(io.BytesIO(data)) as z:
        text = "".join(
            z.read(n).decode()
            for n in z.namelist()
            if re.search(r"(?<!styles)(?<!theme1)\.xml$", n) or n == "xl/styles.xml"
        )
    said = [f"{axis}={value}" for axis, value in choice.items()]
    marks = SHOWN[kind]
    return [s for s in said if s in marks and marks[s] not in text]
