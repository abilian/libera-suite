"""Documents at random, to find a layout that loops or loses text.

    PYTHONPATH=tests python -m support.layouts [COUNT [FIRST]]

with LIBERA_PAYLOAD, and pdftotext.

Sections of one to three columns, continuous or not, some from right to left;
headings kept with the next, tables, footnotes, pictures and boxes the text goes
around, drop caps. Each paragraph, cell and note begins and ends with a mark of
its own. Converted to PDF within a time, every mark must be there, once.

To be run after any change to columns, footnotes, frames or floating objects,
with the payload before and the one after.
"""

from __future__ import annotations

import concurrent.futures
import os
import random
import re
import shutil
import subprocess
import sys
import tempfile
import zipfile
from pathlib import Path
from xml.sax.saxutils import escape

TIME = 90  # seconds, of one conversion
W = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"
OFFICE = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"
SPACES = (
    f'xmlns:w="{W}" xmlns:r="{OFFICE}"'
    ' xmlns:wp="http://schemas.openxmlformats.org/drawingml/2006/wordprocessingDrawing"'
    ' xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main"'
    ' xmlns:wps="http://schemas.microsoft.com/office/word/2010/wordprocessingShape"'
)
WORDS = [
    "garden",
    "water",
    "summer",
    "letter",
    "number",
    "people",
    "always",
    "little",
    "between",
]


class Document:
    def __init__(self, seed: int) -> None:
        self.random = random.Random(seed)
        # As the Word of 2010 lays it out, one in four; the others as today's.
        self.mode = 14 if seed % 4 == 0 else 15
        self.marks: list[str] = []
        self.notes: list[str] = []
        self.shapes = 0

    def text(self, length: int) -> str:
        n = len(self.marks) // 2
        self.marks += [f"b{n:04}q", f"e{n:04}q"]
        words = " ".join(self.random.choice(WORDS) for _ in range(length))
        return escape(f"{self.marks[-2]} {words} {self.marks[-1]}")

    def note(self) -> str:
        n = len(self.notes) + 1
        text = self.text(self.random.choice((3, 12, 40)))
        self.notes.append(
            f'<w:footnote w:id="{n}"><w:p><w:r><w:footnoteRef/></w:r>'
            f'<w:r><w:t xml:space="preserve"> {text}</w:t></w:r></w:p></w:footnote>'
        )
        return f'<w:r><w:footnoteReference w:id="{n}"/></w:r>'

    def shape(self) -> str:
        """A rectangle the text goes around."""
        self.shapes += 1
        pick = self.random.choice
        wide, high = pick((600000, 1500000, 3000000)), pick((400000, 1200000))
        wrap = pick((
            '<wp:wrapSquare wrapText="bothSides"/>',
            "<wp:wrapTopAndBottom/>",
            "<wp:wrapNone/>",
        ))
        return (
            '<w:r><w:drawing><wp:anchor distT="0" distB="0" distL="90000" distR="90000"'
            ' simplePos="0" relativeHeight="1" behindDoc="0" locked="0" layoutInCell="1"'
            ' allowOverlap="1"><wp:simplePos x="0" y="0"/>'
            f'<wp:positionH relativeFrom="{pick(("column", "margin"))}"><wp:align>'
            f"{pick(('left', 'right', 'center'))}</wp:align></wp:positionH>"
            f'<wp:positionV relativeFrom="paragraph"><wp:posOffset>{pick((0, 300000))}'
            f'</wp:posOffset></wp:positionV><wp:extent cx="{wide}" cy="{high}"/>'
            f'{wrap}<wp:docPr id="{self.shapes}" name="s{self.shapes}"/><a:graphic>'
            '<a:graphicData uri="http://schemas.microsoft.com/office/word/2010/'
            'wordprocessingShape"><wps:wsp><wps:cNvSpPr/><wps:spPr><a:xfrm>'
            f'<a:off x="0" y="0"/><a:ext cx="{wide}" cy="{high}"/></a:xfrm>'
            '<a:prstGeom prst="rect"/></wps:spPr><wps:bodyPr/></wps:wsp>'
            "</a:graphicData></a:graphic></wp:anchor></w:drawing></w:r>"
        )

    def paragraph(self, properties: str = "") -> str:
        kind, said = self.random.random(), ""
        length = self.random.choice((2, 10, 30, 80))
        if kind < 0.18:
            said, length = "<w:keepNext/><w:keepLines/>", 3
        elif kind < 0.24:
            said = "<w:pageBreakBefore/>" if self.random.random() < 0.2 else ""
        runs = f"<w:r><w:t>{self.text(length)}</w:t></w:r>"
        if self.random.random() < 0.15:
            runs += self.note()
        if self.random.random() < 0.08:
            runs = self.shape() + runs
        return f"<w:p><w:pPr>{said}{properties}</w:pPr>{runs}</w:p>"

    def table(self) -> str:
        # More, and a mark is cut in two in a narrow column.
        columns, rows = 2, self.random.choice((2, 5, 14))
        made = '<w:tbl><w:tblPr><w:tblW w:w="5000" w:type="pct"/></w:tblPr><w:tblGrid>'
        made += "<w:gridCol/>" * columns + "</w:tblGrid>"
        for _ in range(rows):
            made += "<w:tr>"
            for _ in range(columns):
                note = self.note() if self.random.random() < 0.03 else ""
                made += f"<w:tc><w:p><w:r><w:t>{self.text(1)}</w:t></w:r>{note}</w:p></w:tc>"
            made += "</w:tr>"
        return made + "</w:tbl>"

    def section(self) -> str:
        pick = self.random.choice
        kind = pick(("continuous", "continuous", "continuous", "nextPage"))
        bidi = "<w:bidi/>" if self.random.random() < 0.1 else ""
        line = ' w:sep="1"' if self.random.random() < 0.3 else ""
        return (
            f'<w:sectPr><w:type w:val="{kind}"/><w:pgSz w:w="11906" w:h="16838"/>'
            '<w:pgMar w:top="1200" w:right="1200" w:bottom="1200" w:left="1200"'
            ' w:header="600" w:footer="600" w:gutter="0"/>'
            f'<w:cols w:num="{pick((1, 2, 2, 3))}" w:space="400"{line}/>{bidi}</w:sectPr>'
        )

    def body(self) -> str:
        made = ""
        sections = self.random.randint(1, 4)
        for i in range(sections):
            for _ in range(self.random.choice((1, 6, 18, 30))):
                made += (
                    self.table() if self.random.random() < 0.07 else self.paragraph()
                )
            last = self.section()
            made += (
                self.paragraph(last) if i < sections - 1 else self.paragraph() + last
            )
        return made

    def write(self, path: Path) -> None:
        body = self.body()
        rels = "http://schemas.openxmlformats.org/package/2006/relationships"
        types = "application/vnd.openxmlformats-officedocument.wordprocessingml"
        with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as z:
            z.writestr(
                "[Content_Types].xml",
                '<Types xmlns="http://schemas.openxmlformats.org/package/2006/'
                'content-types"><Default Extension="rels" ContentType="application/'
                'vnd.openxmlformats-package.relationships+xml"/><Default Extension='
                '"xml" ContentType="application/xml"/><Override PartName="/word/'
                f'document.xml" ContentType="{types}.document.main+xml"/><Override '
                f'PartName="/word/footnotes.xml" ContentType="{types}.footnotes+xml"/>'
                f'<Override PartName="/word/settings.xml" ContentType="{types}.settings+xml"/>'
                "</Types>",
            )
            z.writestr(
                "_rels/.rels",
                f'<Relationships xmlns="{rels}"><Relationship Id="r" Type="{OFFICE}/'
                'officeDocument" Target="word/document.xml"/></Relationships>',
            )
            z.writestr(
                "word/_rels/document.xml.rels",
                f'<Relationships xmlns="{rels}"><Relationship Id="f" Type="{OFFICE}/'
                f'footnotes" Target="footnotes.xml"/><Relationship Id="s" Type="{OFFICE}/'
                'settings" Target="settings.xml"/></Relationships>',
            )
            z.writestr(
                "word/document.xml",
                f"<w:document {SPACES}><w:body>{body}</w:body></w:document>",
            )
            z.writestr(
                "word/settings.xml",
                f"<w:settings {SPACES}><w:compat><w:compatSetting"
                ' w:name="compatibilityMode" w:uri="http://schemas.microsoft.com/office/'
                f'word" w:val="{self.mode}"/></w:compat></w:settings>',
            )
            z.writestr(
                "word/footnotes.xml",
                f'<w:footnotes {SPACES}><w:footnote w:type="separator" w:id="-1"><w:p>'
                "<w:r><w:separator/></w:r></w:p></w:footnote><w:footnote w:type="
                '"continuationSeparator" w:id="0"><w:p><w:r><w:continuationSeparator/>'
                f"</w:r></w:p></w:footnote>{''.join(self.notes)}</w:footnotes>",
            )


def check(seed: int) -> str:
    document = Document(seed)
    with tempfile.TemporaryDirectory() as folder:
        path = Path(folder) / "document.docx"
        document.write(path)
        if keep := os.environ.get("KEEP"):
            shutil.copy(path, Path(keep) / f"{seed}.docx")
        command = [Path(sys.executable).with_name("libera"), "--convert", path, "-t"]
        try:
            run = subprocess.run(
                [*command, "pdf", "--outdir", folder],
                capture_output=True,
                timeout=TIME,
                check=False,
            )
        except subprocess.TimeoutExpired:
            return "LOOPS"
        pdf = path.with_suffix(".pdf")
        if run.returncode or not pdf.exists():
            return "NOT CONVERTED"
        text = re.sub(
            r"\s",
            "",
            subprocess.run(
                ["pdftotext", "-raw", pdf, "-"],
                capture_output=True,
                text=True,
                check=True,
            ).stdout,
        )
    gone = [mark for mark in document.marks if mark not in text]
    twice = [mark for mark in document.marks if text.count(mark) > 1]
    said = f"{len(gone)} of {len(document.marks)} marks gone {gone[:4]}" if gone else ""
    return said + (f" {len(twice)} printed twice {twice[:4]}" if twice else "")


def main() -> None:
    count, first = (int(x) for x in [*sys.argv[1:], "120", "0"][:2])
    if len(sys.argv) == 2:
        first = 0
    seeds = range(first, first + count)
    with concurrent.futures.ThreadPoolExecutor(6) as pool:
        found = dict(zip(seeds, pool.map(check, seeds), strict=True))
    lines = [f"{seed} {said}" for seed, said in found.items() if said]
    lines.append(f"{count - len(lines)} of {count} as they should be")
    sys.stdout.write("\n".join(lines) + "\n")


if __name__ == "__main__":
    main()
