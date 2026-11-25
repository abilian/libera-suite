"""A Word document of a choice, with python-docx where it can and XML where not."""

from __future__ import annotations

from typing import TYPE_CHECKING

from docx import Document
from docx.enum.section import WD_ORIENT, WD_SECTION
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import (
    WD_ALIGN_PARAGRAPH,
    WD_LINE_SPACING,
    WD_TAB_ALIGNMENT,
    WD_TAB_LEADER,
)
from docx.opc.constants import RELATIONSHIP_TYPE as RT
from docx.opc.packuri import PackURI
from docx.opc.part import Part
from docx.oxml import OxmlElement, parse_xml
from docx.oxml.ns import nsdecls, qn
from docx.shared import Emu, Mm, Pt, RGBColor
from images import picture
from text import LANGUAGES

if TYPE_CHECKING:
    import random
    from pathlib import Path

    from design import Choice

PAPER = {
    "a4": (210, 297), "a4-landscape": (297, 210), "letter": (215.9, 279.4), "a5": (148, 210),
}  # fmt: skip
MC = "http://schemas.openxmlformats.org/markup-compatibility/2006"
FOOTNOTES = (
    "application/vnd.openxmlformats-officedocument.wordprocessingml.footnotes+xml"
)
# How many sections of text, and of how many sentences: a letter is not a report.
LENGTH = {
    "letter": (1, 6), "report": (5, 8), "minutes": (4, 5), "cv": (4, 3), "invoice": (1, 2),
    "form": (2, 2), "newsletter": (4, 6), "worksheet": (3, 3), "timetable": (1, 2),
    "leaflet": (3, 4),
}  # fmt: skip
# These are tables of something, whatever else they have.
NEEDS_TABLE = {"invoice": "amounts", "timetable": "grid"}
CHARACTERS = (
    ("bold", True), ("bold", None), ("italic", True), ("underline", True),
    ("small_caps", True), ("strike", True), ("superscript", True), ("size", Pt(16)),
)  # fmt: skip
COLOURS = (0x1F3864, 0x006064, 0x7F3F00, 0x385723, 0x7030A0)


def element(tag: str, **values: str | int) -> OxmlElement:
    made = OxmlElement(tag)
    for name, value in values.items():
        made.set(qn(f"w:{name}"), str(value))
    return made


# The order the schema asks of these properties; Word repairs or refuses others.
P_ORDER = [
    "pStyle",
    "keepNext",
    "keepLines",
    "pageBreakBefore",
    "framePr",
    "widowControl",
    "numPr",
    "suppressLineNumbers",
    "pBdr",
    "shd",
    "tabs",
    "suppressAutoHyphens",
    "kinsoku",
    "wordWrap",
    "overflowPunct",
    "topLinePunct",
    "autoSpaceDE",
    "autoSpaceDN",
    "bidi",
    "adjustRightInd",
    "snapToGrid",
    "spacing",
    "ind",
    "contextualSpacing",
    "mirrorIndents",
    "suppressOverlap",
    "jc",
    "textDirection",
    "textAlignment",
    "textboxTightWrap",
    "outlineLvl",
    "divId",
    "cnfStyle",
    "rPr",
    "sectPr",
    "pPrChange",
]
R_ORDER = [
    "rStyle",
    "rFonts",
    "b",
    "bCs",
    "i",
    "iCs",
    "caps",
    "smallCaps",
    "strike",
    "dstrike",
    "outline",
    "shadow",
    "emboss",
    "imprint",
    "noProof",
    "snapToGrid",
    "vanish",
    "webHidden",
    "color",
    "spacing",
    "w",
    "kern",
    "position",
    "sz",
    "szCs",
    "highlight",
    "u",
    "effect",
    "bdr",
    "shd",
    "fitText",
    "vertAlign",
    "rtl",
    "cs",
    "em",
    "lang",
    "eastAsianLayout",
    "specVanish",
    "oMath",
]


S_ORDER = [
    "headerReference",
    "footerReference",
    "footnotePr",
    "endnotePr",
    "type",
    "pgSz",
    "pgMar",
    "paperSrc",
    "pgBorders",
    "lnNumType",
    "pgNumType",
    "cols",
    "formProt",
    "vAlign",
    "noEndnote",
    "titlePg",
    "textDirection",
    "bidi",
    "rtlGutter",
    "docGrid",
    "printerSettings",
    "sectPrChange",
]


def put(parent, child, order: list[str]) -> None:
    def place(e) -> int:
        return order.index(e.tag.split("}")[1])

    for old in parent.findall(child.tag):
        parent.remove(old)
    for i, e in enumerate(parent):
        if place(e) > place(child):
            parent.insert(i, child)
            return
    parent.append(child)


class Writer:
    def __init__(self, choice: Choice, draw: random.Random) -> None:
        self.choice, self.draw = choice, draw
        self.language = LANGUAGES[choice["language"]]
        self.colour = RGBColor.from_string(f"{draw.choice(COLOURS):06X}")
        self.document = Document()
        self.notes: list[str] = []
        self.shapes = 0
        self.at = draw.randrange(len(self.language.sentences))

    # Text

    def say(self, count: int) -> str:
        from_ = self.at
        self.at += count
        every = self.language.sentences
        return " ".join(every[i % len(every)] for i in range(from_, from_ + count))

    def mark(self, paragraph) -> None:
        """Right to left, where the language is: the paragraph and its runs."""
        if not self.language.rtl:
            return
        put(paragraph._p.get_or_add_pPr(), element("w:bidi"), P_ORDER)
        for run in paragraph.runs:
            put(run._r.get_or_add_rPr(), element("w:rtl"), R_ORDER)

    def paragraph(self, text: str, style: str | None = None, *, body: bool = False):
        made = self.document.add_paragraph(text, style)
        self.mark(made)
        if body:
            self.set_body(made)
        return made

    def set_body(self, paragraph) -> None:
        shape = paragraph.paragraph_format
        if self.choice["text"] != "left":
            shape.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
        if self.choice["lines"] == "wide":
            shape.line_spacing = 1.5
        elif self.choice["lines"] == "exact":
            shape.line_spacing_rule, shape.line_spacing = (
                WD_LINE_SPACING.EXACTLY,
                Pt(15),
            )

    def heading(self, text: str, level: int) -> None:
        self.paragraph(text, f"Heading {level}")

    # The document's own

    def set_styles(self) -> None:
        styles = self.document.styles
        for name in (
            "Normal",
            "Title",
            "Subtitle",
            *(f"Heading {n}" for n in (1, 2, 3)),
        ):
            font = styles[name].font
            fonts = styles[name].element.get_or_add_rPr().get_or_add_rFonts()
            for of_theme in [a for a in fonts.attrib if "Theme" in a or "theme" in a]:
                del fonts.attrib[of_theme]
            for which in ("ascii", "hAnsi", "cs", "eastAsia"):
                fonts.set(qn(f"w:{which}"), self.choice["font"])
            if name != "Normal":
                font.color.rgb = self.colour
        styles["Normal"].font.size = Pt(self.draw.choice((10, 11, 12)))
        normal = styles["Normal"].element.get_or_add_rPr()
        tag = self.language.tag
        lang = (
            element("w:lang", val=tag, bidi=tag)
            if self.language.rtl
            else element("w:lang", val=tag)
        )
        put(normal, lang, R_ORDER)

    def set_page(self) -> None:
        section = self.document.sections[0]
        wide, high = PAPER[self.choice["paper"]]
        section.page_width, section.page_height = Mm(wide), Mm(high)
        if wide > high:
            section.orientation = WD_ORIENT.LANDSCAPE
        margin = Mm(15 if self.choice["paper"] == "a5" else 22)
        section.left_margin = section.right_margin = margin
        section.top_margin = section.bottom_margin = margin
        self.room = Emu(section.page_width - 2 * margin)
        if self.language.rtl:
            section._sectPr.append(element("w:bidi"))

    def set_heads(self) -> None:
        kind, section = self.choice["head"], self.document.sections[0]
        if kind == "none":
            return
        if kind == "first-differs":
            section.different_first_page_header_footer = True
            section.first_page_header.paragraphs[0].text = self.language.heads[
                0
            ].upper()
        if kind == "odd-even":
            self.document.settings.odd_and_even_pages_header_footer = True
            even = section.even_page_header.paragraphs[0]
            even.text = self.language.heads[1]
            self.mark(even)
        head = section.header.paragraphs[0]
        head.text = self.language.heads[0]
        self.mark(head)
        foot = section.footer.paragraphs[0]
        foot.alignment = WD_ALIGN_PARAGRAPH.CENTER
        for instruction in ("PAGE", "NUMPAGES"):
            if instruction == "NUMPAGES":
                foot.add_run(" / ")
            field = element("w:fldSimple", instr=instruction)
            field.append(parse_xml(f"<w:r {nsdecls('w')}><w:t>1</w:t></w:r>"))
            foot._p.append(field)

    def set_hyphens(self) -> None:
        if self.choice["text"] == "hyphenated":
            settings = self.document.settings.element
            # After these, as the schema has it.
            after = [
                e for e in settings
                if e.tag.split("}")[1]
                in {"writeProtection", "view", "zoom", "removePersonalInformation",
                    "embedTrueTypeFonts", "embedSystemFonts", "saveSubsetFonts",
                    "bordersDoNotSurroundHeader", "bordersDoNotSurroundFooter",
                    "proofState", "attachedTemplate", "defaultTabStop", "stylePaneFormatFilter"}
            ]  # fmt: skip
            wanted = element("w:autoHyphenation", val="1")
            if after:
                after[-1].addnext(wanted)
            else:
                settings.insert(0, wanted)

    # What is asked for

    def add_list(self) -> None:
        kind = self.choice["list"]
        if kind == "none":
            return
        style = "List Number" if kind == "numbers" else "List Bullet"
        for i in range(5):
            deeper = " 2" if kind == "levels" and i in {1, 2, 4} else ""
            self.paragraph(self.say(1), style + deeper)

    def amounts(self) -> list[tuple[str, str]]:
        point = self.language.decimal
        rows = []
        for word in self.language.words[2:6]:
            whole, cents = self.draw.randrange(8, 4000), self.draw.randrange(100)
            rows.append((word, f"{whole}{point}{cents:02}"))
        return rows

    def add_table(self) -> None:
        kind = self.choice["table"]
        if kind == "none":
            kind = NEEDS_TABLE.get(self.choice["sort"], "none")
        if kind == "none":
            return
        words = self.language.words
        if kind == "amounts":
            rows = [(words[0], words[1]), *self.amounts()]
            table = self.document.add_table(len(rows), 2)
            for y, row in enumerate(rows):
                for x, text in enumerate(row):
                    cell = table.cell(y, x).paragraphs[0]
                    cell.text = text
                    if x == 1:
                        cell.paragraph_format.tab_stops.add_tab_stop(
                            Mm(25), WD_TAB_ALIGNMENT.DECIMAL
                        )
                    self.mark(cell)
            table.style = (
                "Light List Accent 1" if self.draw.random() < 0.5 else "Table Grid"
            )
        else:
            high, wide = (40, 4) if kind == "long" else (5, 4)
            table = self.document.add_table(high, wide, "Table Grid")
            for y in range(high):
                for x in range(wide):
                    cell = table.cell(y, x).paragraphs[0]
                    cell.text = (
                        words[(x + y) % len(words)]
                        if y == 0 or x == 0
                        else str(self.draw.randrange(1000))
                    )
                    if y == 0:
                        cell.runs[0].bold = True
                    self.mark(cell)
            if kind == "merged":
                for a, b in (((0, 1), (0, 3)), ((2, 0), (3, 0)), ((2, 2), (3, 3))):
                    first, last = table.cell(*a), table.cell(*b)
                    for x in range(a[1], b[1] + 1):
                        for y in range(a[0], b[0] + 1):
                            if (y, x) != a:
                                table.cell(y, x).text = ""
                    kept = first.text
                    joined = first.merge(last)
                    joined.text = kept
                    self.mark(joined.paragraphs[0])
            elif kind == "long":
                table.rows[0]._tr.get_or_add_trPr().append(element("w:tblHeader"))
        table.alignment = WD_TABLE_ALIGNMENT.CENTER
        self.paragraph("")

    def add_picture(self) -> None:
        kind = self.choice["picture"]
        if kind == "none":
            return
        width = Emu(min(self.column // 2, Mm(60)))
        if kind == "box":
            self.add_box(width)
            return
        paragraph = self.paragraph(self.say(4) if kind != "inline" else "", body=True)
        run = paragraph.add_run()
        shape = run.add_picture(picture(self.draw), width=width)
        if kind != "inline":
            self.float_(shape._inline, kind)

    def float_(self, inline, side: str) -> None:
        self.shapes += 1
        extent = inline.extent
        anchor = parse_xml(
            f'<wp:anchor {nsdecls("wp", "a", "pic", "r")} distT="0" distB="0" distL="114300"'
            ' distR="114300" simplePos="0" relativeHeight="251658240" behindDoc="0" locked="0"'
            ' layoutInCell="1" allowOverlap="1"><wp:simplePos x="0" y="0"/><wp:positionH'
            f' relativeFrom="column"><wp:align>{side}</wp:align></wp:positionH><wp:positionV'
            ' relativeFrom="paragraph"><wp:posOffset>0</wp:posOffset></wp:positionV>'
            f'<wp:extent cx="{extent.cx}" cy="{extent.cy}"/><wp:effectExtent l="0" t="0" r="0"'
            ' b="0"/><wp:wrapSquare wrapText="bothSides"/></wp:anchor>'
        )
        for name in ("wp:docPr", "wp:cNvGraphicFramePr", "a:graphic"):
            found = inline.find(qn(name))
            if found is not None:
                anchor.append(found)
        inline.getparent().replace(inline, anchor)

    def add_box(self, width: int) -> None:
        self.shapes += 1
        paragraph = self.paragraph(self.say(3), body=True)
        wps = "http://schemas.microsoft.com/office/word/2010/wordprocessingShape"
        right = "<w:bidi/>" if self.language.rtl else ""
        run = "<w:rPr><w:rtl/></w:rPr>" if self.language.rtl else ""
        paragraph.add_run()._r.append(
            parse_xml(
                f'<mc:AlternateContent {nsdecls("w", "wp", "a")} xmlns:wps="{wps}" xmlns:mc="{MC}">'
                '<mc:Choice Requires="wps"><w:drawing><wp:anchor distT="0"'
                ' distB="0" distL="114300" distR="114300" simplePos="0" relativeHeight="251659264"'
                ' behindDoc="0" locked="0" layoutInCell="1" allowOverlap="1"><wp:simplePos x="0"'
                ' y="0"/><wp:positionH relativeFrom="column"><wp:align>right</wp:align>'
                '</wp:positionH><wp:positionV relativeFrom="paragraph"><wp:posOffset>0'
                f'</wp:posOffset></wp:positionV><wp:extent cx="{width}" cy="1080000"/>'
                '<wp:effectExtent l="0" t="0" r="0" b="0"/><wp:wrapSquare wrapText="bothSides"/>'
                f'<wp:docPr id="{900 + self.shapes}" name="Box {self.shapes}"/>'
                "<wp:cNvGraphicFramePr/>"
                f'<a:graphic><a:graphicData uri="{wps}"><wps:wsp><wps:cNvSpPr txBox="1"/><wps:spPr>'
                f'<a:xfrm><a:off x="0" y="0"/><a:ext cx="{width}" cy="1080000"/></a:xfrm>'
                '<a:prstGeom prst="roundRect"><a:avLst/></a:prstGeom><a:solidFill><a:srgbClr'
                ' val="FFF4E0"/></a:solidFill><a:ln w="12700"><a:solidFill><a:srgbClr'
                f' val="{self.colour}"/></a:solidFill></a:ln></wps:spPr><wps:txbx><w:txbxContent>'
                f"<w:p><w:pPr>{right}</w:pPr><w:r>{run}<w:t>{self.language.sentences[2]}</w:t></w:r>"
                '</w:p></w:txbxContent></wps:txbx><wps:bodyPr wrap="square" lIns="91440"'
                ' tIns="45720" rIns="91440" bIns="45720" anchor="ctr"/></wps:wsp></a:graphicData>'
                "</a:graphic></wp:anchor></w:drawing></mc:Choice></mc:AlternateContent>"
            )
        )

    def add_detail(self) -> None:
        kind = self.choice["detail"]
        if kind == "link":
            self.add_link()
        elif kind == "drop-cap":
            self.add_drop_cap()
        elif kind == "leaders":
            for page, head in enumerate(self.language.heads, 1):
                line = self.paragraph(f"{head}\t{page}")
                line.paragraph_format.tab_stops.add_tab_stop(
                    self.column, WD_TAB_ALIGNMENT.RIGHT, WD_TAB_LEADER.DOTS
                )
        elif kind == "page-border":
            self.add_page_border()
        elif kind == "characters":
            self.add_characters()
        elif kind == "footnotes":
            paragraph = self.paragraph(self.say(2), body=True)
            for text in self.language.sentences[:2]:
                self.add_footnote(paragraph, text)
        elif kind == "shading":
            paragraph = self.paragraph(self.say(2), body=True)
            shape = paragraph._p.get_or_add_pPr()
            shape_borders = element("w:pBdr")
            for side in ("top", "left", "bottom", "right"):
                shape_borders.append(
                    element(f"w:{side}", val="single", sz=8, space=4, color=self.colour)
                )
            put(shape, shape_borders, P_ORDER)
            put(
                shape,
                element("w:shd", val="clear", color="auto", fill="E8F1E4"),
                P_ORDER,
            )

    def add_link(self) -> None:
        paragraph = self.paragraph(self.say(1) + " ")
        rel = self.document.part.relate_to(
            "https://example.org/", RT.HYPERLINK, is_external=True
        )
        paragraph._p.append(
            parse_xml(
                f'<w:hyperlink {nsdecls("w", "r")} r:id="{rel}"><w:r><w:rPr><w:color'
                ' w:val="0563C1"/><w:u w:val="single"/></w:rPr><w:t>example.org</w:t></w:r>'
                "</w:hyperlink>"
            )
        )

    def add_drop_cap(self) -> None:
        text = self.say(5)
        first = self.paragraph(text[0])
        shape = first._p.get_or_add_pPr()
        put(
            shape,
            element(
                "w:framePr",
                dropCap="drop",
                lines=3,
                wrap="around",
                vAnchor="text",
                hAnchor="text",
            ),
            P_ORDER,
        )
        shape_format = first.paragraph_format
        shape_format.keep_with_next = True
        shape_format.space_after = Pt(0)
        shape_format.line_spacing_rule = WD_LINE_SPACING.EXACTLY
        shape_format.line_spacing = Pt(41)
        first.runs[0].font.size = Pt(48)
        self.paragraph(text[1:], body=True)

    def add_page_border(self) -> None:
        borders = element("w:pgBorders", offsetFrom="page")
        for side in ("top", "left", "bottom", "right"):
            borders.append(
                element(f"w:{side}", val="single", sz=12, space=24, color=self.colour)
            )
        properties = self.document.sections[0]._sectPr
        properties.find(qn("w:pgMar")).addnext(borders)

    def add_characters(self) -> None:
        paragraph = self.paragraph("", body=True)
        for i, word in enumerate(self.say(2).split()):
            run = paragraph.add_run(word + " ")
            name, value = CHARACTERS[i % len(CHARACTERS)]
            setattr(run.font, name, value)
        self.mark(paragraph)

    def add_footnote(self, paragraph, text: str) -> None:
        self.notes.append(text)
        paragraph._p.append(
            parse_xml(
                f'<w:r {nsdecls("w")}><w:rPr><w:vertAlign w:val="superscript"/></w:rPr>'
                f'<w:footnoteReference w:id="{len(self.notes)}"/></w:r>'
            )
        )

    def write_footnotes(self) -> None:
        if not self.notes:
            return
        fixed = "".join(
            f'<w:footnote w:type="{kind}" w:id="{n}"><w:p><w:r><w:{kind}/></w:r></w:p></w:footnote>'
            for n, kind in ((-1, "separator"), (0, "continuationSeparator"))
        )
        right, run = ("<w:bidi/>", "<w:rtl/>") if self.language.rtl else ("", "")
        told = "".join(
            f'<w:footnote w:id="{n}"><w:p><w:pPr>{right}</w:pPr><w:r><w:rPr><w:vertAlign'
            f' w:val="superscript"/></w:rPr><w:footnoteRef/></w:r><w:r><w:rPr>{run}</w:rPr>'
            f'<w:t xml:space="preserve"> {text}</w:t></w:r></w:p></w:footnote>'
            for n, text in enumerate(self.notes, 1)
        )
        xml = f"<w:footnotes {nsdecls('w')}>{fixed}{told}</w:footnotes>".encode()
        package = self.document.part.package
        part = Part(PackURI("/word/footnotes.xml"), FOOTNOTES, xml, package)
        self.document.part.relate_to(part, RT.FOOTNOTES)

    # What it is

    def top(self) -> None:
        heads, sort = self.language.heads, self.choice["sort"]
        if sort == "letter":
            for line in (self.language.words[7], "12 Example Street", "00000"):
                self.paragraph(line).paragraph_format.space_after = Pt(0)
            date = self.paragraph("12.06.2026")
            date.alignment = WD_ALIGN_PARAGRAPH.RIGHT
            date.paragraph_format.space_before = Pt(30)
        elif sort == "cv":
            self.paragraph(heads[2], "Title")
            self.paragraph(
                "a@example.org\t01 99 00 00 00"
            ).paragraph_format.tab_stops.add_tab_stop(self.room, WD_TAB_ALIGNMENT.RIGHT)
        elif sort in {"leaflet", "newsletter"}:
            title = self.paragraph(heads[0], "Title")
            title.alignment = WD_ALIGN_PARAGRAPH.CENTER
            shade = element("w:shd", val="clear", color="auto", fill=str(self.colour))
            put(title._p.get_or_add_pPr(), shade, P_ORDER)
            title.runs[0].font.color.rgb = RGBColor(255, 255, 255)
        else:
            self.paragraph(heads[0], "Title")
            if sort in {"report", "minutes"}:
                self.paragraph(heads[4], "Subtitle")

    def set_columns(self) -> None:
        count = {"one": 1, "two": 2, "three": 3}[self.choice["columns"]]
        self.column = Emu(int(self.room / count - Mm(5) * (count > 1)))
        if count == 1:
            return
        section = self.document.add_section(WD_SECTION.CONTINUOUS)
        columns = section._sectPr.find(qn("w:cols"))
        if columns is None:
            columns = element("w:cols")
            section._sectPr.append(columns)
        for name, value in (
            ("num", count),
            ("space", 425),
            ("sep", self.draw.randrange(2)),
        ):
            columns.set(qn(f"w:{name}"), str(value))

    def body(self) -> None:
        sections, length = LENGTH[self.choice["sort"]]
        extras = [self.add_list, self.add_table, self.add_picture, self.add_detail]
        self.draw.shuffle(extras)
        for i in range(sections):
            if self.choice["sort"] not in {"letter", "invoice"}:
                self.heading(self.language.heads[i % 5], 1 + (i % 3 == 2))
            self.paragraph(self.say(length - length // 2), body=True)
            if length // 2:
                self.paragraph(self.say(length // 2), body=True)
            for add in extras[i::sections]:
                add()
            if self.choice["sort"] in {"form", "worksheet"}:
                line = self.paragraph(f"{self.language.words[i]} :\t")
                line.paragraph_format.tab_stops.add_tab_stop(
                    self.column, WD_TAB_ALIGNMENT.RIGHT, WD_TAB_LEADER.LINES
                )
        if self.choice["columns"] != "one":
            # What follows is across the page again, so the columns end alike.
            end = self.document.add_section(WD_SECTION.CONTINUOUS)
            for name in ("num", "sep"):
                end._sectPr.find(qn("w:cols")).attrib.pop(qn(f"w:{name}"), None)
            self.paragraph(self.say(1))

    def build(self) -> None:
        self.set_styles()
        self.set_page()
        self.set_heads()
        self.set_hyphens()
        self.top()
        self.set_columns()
        self.body()
        self.write_footnotes()
        for properties in self.document.element.iter(qn("w:sectPr")):
            properties[:] = sorted(
                properties, key=lambda e: S_ORDER.index(e.tag.split("}")[1])
            )
        self.document.settings.element.find(qn("w:zoom")).set(qn("w:percent"), "100")


def build(choice: Choice, draw: random.Random, path: Path) -> None:
    writer = Writer(choice, draw)
    # Its template names other fonts, in the theme: the styles say ours.
    writer.build()
    writer.document.save(str(path))
