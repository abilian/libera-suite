"""A deck of a choice: a title, then a slide for each thing it has."""

from __future__ import annotations

import itertools
from typing import TYPE_CHECKING

from images import picture
from lxml import etree
from pptx import Presentation
from pptx.chart.data import CategoryChartData, XyChartData
from pptx.dml.color import RGBColor
from pptx.enum.chart import XL_CHART_TYPE, XL_LEGEND_POSITION
from pptx.enum.shapes import MSO_CONNECTOR, MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.oxml.ns import qn
from pptx.util import Emu, Mm, Pt
from text import LANGUAGES

if TYPE_CHECKING:
    import random
    from pathlib import Path

    from design import Choice

SIZES = {
    "wide": (12192000, 6858000),
    "four-three": (9144000, 6858000),
    "a4": (9906000, 6858000),
}
CHARTS = {
    "column": XL_CHART_TYPE.COLUMN_CLUSTERED,
    "stacked": XL_CHART_TYPE.COLUMN_STACKED,
    "bar": XL_CHART_TYPE.BAR_CLUSTERED,
    "line": XL_CHART_TYPE.LINE_MARKERS,
    "pie": XL_CHART_TYPE.PIE,
    "doughnut": XL_CHART_TYPE.DOUGHNUT,
    "scatter": XL_CHART_TYPE.XY_SCATTER,
}
COLOURS = ("1F3864", "006064", "7F3F00", "385723", "7030A0")
SLIDES_OF_TEXT = {
    "lesson": 3,
    "results": 1,
    "project": 2,
    "poster": 0,
    "agenda": 1,
    "portrait": 1,
}
A = "http://schemas.openxmlformats.org/drawingml/2006/main"


class Maker:
    def __init__(self, choice: Choice, draw: random.Random) -> None:
        self.choice, self.draw = choice, draw
        self.language = LANGUAGES[choice["language"]]
        self.colour = draw.choice(COLOURS)
        self.deck = Presentation()
        wide, high = SIZES[choice["size"]]
        self.deck.slide_width, self.deck.slide_height = Emu(wide), Emu(high)
        self.wide, self.high = wide, high
        self.at = draw.randrange(len(self.language.sentences))

    def say(self, count: int = 1) -> str:
        every = self.language.sentences
        text = " ".join(every[(self.at + i) % len(every)] for i in range(count))
        self.at += count
        return text

    @property
    def ink(self) -> str:
        return "FFFFFF" if self.choice["ground"] in {"dark", "picture"} else "222222"

    def write(
        self, frame, text: str, size: float, *, bold: bool = False, ink: str = ""
    ):
        paragraph = frame.paragraphs[0]
        paragraph.text = text
        self.dress(paragraph, size, bold=bold, ink=ink)
        return paragraph

    def dress(
        self, paragraph, size: float, *, bold: bool = False, ink: str = ""
    ) -> None:
        if self.language.rtl:
            paragraph._p.get_or_add_pPr().set("rtl", "1")
            paragraph.alignment = PP_ALIGN.RIGHT
        for run in paragraph.runs:
            font = run.font
            font.size, font.bold, font.name = Pt(size), bold, self.choice["font"]
            font.color.rgb = RGBColor.from_string(ink or self.ink)
            properties = run._r.get_or_add_rPr()
            properties.set("lang", self.language.tag)
            script = etree.SubElement(properties, qn("a:cs"))
            script.set("typeface", self.choice["font"])

    def slide(self, title: str):
        slide = self.deck.slides.add_slide(self.deck.slide_layouts[6])
        fill = slide.background.fill
        ground = self.choice["ground"]
        if ground == "gradient":
            fill.gradient()
            fill.gradient_angle = 90
            for stop, colour in zip(
                fill.gradient_stops, ("FFFFFF", "CFE3DA"), strict=True
            ):
                stop.color.rgb = RGBColor.from_string(colour)
        elif ground != "plain":
            fill.solid()
            fill.fore_color.rgb = RGBColor.from_string(self.colour)
        if ground == "picture":
            slide.shapes.add_picture(
                picture(self.draw), 0, 0, Emu(self.wide), Emu(self.high)
            )
            veil = slide.shapes.add_shape(
                MSO_SHAPE.RECTANGLE, 0, 0, Emu(self.wide), Emu(self.high)
            )
            veil.fill.solid()
            veil.fill.fore_color.rgb = RGBColor(0, 0, 0)
            alpha = etree.SubElement(
                veil.fill._xPr.find(f".//{{{A}}}srgbClr"), qn("a:alpha")
            )
            alpha.set("val", "60000")
            veil.line.fill.background()
        box = slide.shapes.add_textbox(
            Emu(self.wide // 16), Mm(8), Emu(self.wide * 14 // 16), Mm(20)
        )
        box.text_frame.word_wrap = True
        self.write(box.text_frame, title, 30, bold=True)
        return slide

    def area(self) -> tuple[Emu, Emu, Emu, Emu]:
        return (
            Emu(self.wide // 16), Mm(36), Emu(self.wide * 14 // 16), Emu(self.high - Mm(50)),
        )  # fmt: skip

    def title(self) -> None:
        slide = self.slide(self.language.heads[0])
        x, y, w, _ = self.area()
        box = slide.shapes.add_textbox(x, Emu(y + Mm(30)), w, Mm(40))
        box.text_frame.word_wrap = True
        self.write(box.text_frame, self.say(2), 20)
        line = slide.shapes.add_connector(MSO_CONNECTOR.STRAIGHT, x, y, Emu(x + w), y)
        line.line.color.rgb, line.line.width = RGBColor.from_string(self.ink), Pt(3)

    def text(self, number: int) -> None:
        slide = self.slide(self.language.heads[1 + number % 4])
        box = slide.shapes.add_textbox(*self.area())
        frame, how, kind = box.text_frame, self.choice["text"], self.choice["list"]
        frame.word_wrap = True
        if how == "middle":
            frame.vertical_anchor = MSO_ANCHOR.MIDDLE
        properties = frame._txBody.bodyPr
        if how == "columns":
            properties.set("numCol", "2")
            properties.set("spcCol", "360000")
        elif how == "upright":
            properties.set("vert", "vert270")
        for i in range(5):
            paragraph = frame.paragraphs[0] if i == 0 else frame.add_paragraph()
            paragraph.text = self.say()
            level = 1 if kind == "levels" and i in {1, 2, 4} else 0
            self.dress(paragraph, 16 - 2 * level)
            if how == "spaced":
                paragraph.line_spacing, paragraph.space_after = 1.4, Pt(8)
            self.bullet(paragraph, kind, level)

    @staticmethod
    def bullet(paragraph, kind: str, level: int) -> None:
        if kind == "none":
            return
        properties = paragraph._p.get_or_add_pPr()
        properties.set("lvl", str(level))
        properties.set("marL", str(342900 + 400000 * level))
        properties.set("indent", "-342900")
        if kind == "numbers":
            etree.SubElement(properties, qn("a:buAutoNum")).set("type", "arabicPeriod")
        else:
            etree.SubElement(properties, qn("a:buFont")).set("typeface", "Arial")
            etree.SubElement(properties, qn("a:buChar")).set(
                "char", "–" if level else "•"
            )

    def table(self) -> None:
        kind, words = self.choice["table"], self.language.words
        slide = self.slide(self.language.heads[2])
        x, y, w, _ = self.area()
        table = slide.shapes.add_table(5, 4, x, y, w, Mm(60)).table
        table.horz_banding = kind == "banded"
        for row in range(5):
            for column in range(4):
                text = (
                    words[(row + column) % 9]
                    if 0 in {row, column}
                    else str(self.draw.randrange(1000))
                )
                cell = table.cell(row, column)
                ink = "FFFFFF" if row == 0 else "222222"
                self.write(cell.text_frame, text, 14, bold=row == 0, ink=ink)
        if kind == "merged":
            for a, b in (((0, 1), (0, 3)), ((2, 0), (3, 0)), ((2, 2), (3, 3))):
                for row in range(a[0], b[0] + 1):
                    for column in range(a[1], b[1] + 1):
                        if (row, column) != a:
                            table.cell(row, column).text_frame.clear()
                table.cell(*a).merge(table.cell(*b))

    def chart(self) -> None:
        kind, words = self.choice["chart"], self.language.words
        slide = self.slide(self.language.heads[1])
        if kind == "scatter":
            data = XyChartData()
            for name in words[7:9]:
                points = data.add_series(name)
                for _ in range(6):
                    points.add_data_point(
                        self.draw.randrange(1, 50), self.draw.randrange(1, 50)
                    )
        else:
            data = CategoryChartData()
            data.categories = words[2:6]
            for name in words[7:9] if kind not in {"pie", "doughnut"} else words[7:8]:
                data.add_series(name, [self.draw.randrange(5, 60) for _ in range(4)])
        chart = slide.shapes.add_chart(CHARTS[kind], *self.area(), data).chart
        chart.has_legend = True
        chart.legend.position = self.draw.choice((
            XL_LEGEND_POSITION.BOTTOM,
            XL_LEGEND_POSITION.RIGHT,
        ))
        chart.legend.include_in_layout = False
        chart.font.name, chart.font.size = self.choice["font"], Pt(12)
        chart.font.color.rgb = RGBColor.from_string(self.ink)
        if self.draw.random() < 0.5 and kind != "scatter":
            chart.plots[0].has_data_labels = True

    def shapes(self) -> None:
        kind = self.choice["shapes"]
        slide = self.slide(self.language.heads[3])
        x, y, w, _ = self.area()
        side, gap = w // 4, w // 8
        made = []
        forms = (MSO_SHAPE.ROUNDED_RECTANGLE, MSO_SHAPE.DIAMOND, MSO_SHAPE.OVAL)
        holder = (
            slide.shapes.add_group_shape().shapes if kind == "group" else slide.shapes
        )
        for i, form in enumerate(forms):
            shape = holder.add_shape(
                form, Emu(x + i * (side + gap)), Emu(y + Mm(20)), Emu(side), Mm(36)
            )
            shape.fill.solid()
            shape.fill.fore_color.rgb = RGBColor.from_string(COLOURS[i])
            shape.line.color.rgb = RGBColor(255, 255, 255)
            shape.text_frame.word_wrap = True
            self.write(shape.text_frame, self.language.words[2 + i], 14, ink="FFFFFF")
            if kind != "shadow":
                etree.SubElement(shape._element.spPr, qn("a:effectLst"))
            if kind == "rotated":
                shape.rotation = 15 * (i + 1)
            elif kind == "outline":
                shape.line.width = Pt(2 + 2 * i)
                etree.SubElement(shape.line._ln, qn("a:prstDash")).set(
                    "val", ("dash", "dot", "lgDashDot")[i]
                )
            made.append(shape)
        if kind == "flow":
            for a, b in itertools.pairwise(made):
                joined = slide.shapes.add_connector(MSO_CONNECTOR.ELBOW, 0, 0, 0, 0)
                joined.begin_connect(a, 3)
                joined.end_connect(b, 1 if b is made[1] else 2)
                joined.line.color.rgb, joined.line.width = (
                    RGBColor.from_string(self.ink),
                    Pt(2),
                )
                etree.SubElement(joined.line._ln, qn("a:tailEnd")).set(
                    "type", "triangle"
                )

    def picture(self) -> None:
        slide = self.slide(self.language.heads[4])
        x, y, _, h = self.area()
        shown = slide.shapes.add_picture(picture(self.draw), x, y, height=h)
        if self.choice["picture"] == "cropped":
            shown.crop_left, shown.crop_bottom = 0.2, 0.15
            shown.width = int(shown.width * 0.8)
            shown.height = int(shown.height * 0.85)

    def extra(self) -> None:
        kind, slides = self.choice["extra"], list(self.deck.slides)
        if kind == "notes":
            slides[0].notes_slide.notes_text_frame.text = self.say(2)
        elif kind == "hidden-slide":
            slides[-1]._element.set("show", "0")
        elif kind == "link":
            for shape in slides[0].shapes:
                if shape.has_text_frame and shape.text_frame.paragraphs[0].runs:
                    shape.text_frame.paragraphs[0].runs[
                        0
                    ].hyperlink.address = "https://example.org/"
                    break

    def build(self) -> None:
        self.title()
        for number in range(
            SLIDES_OF_TEXT[self.choice["sort"]] or self.choice["list"] != "none"
        ):
            self.text(number)
        if self.choice["list"] == "none" and self.choice["text"] != "top":
            self.text(3)
        for part in ("table", "chart", "shapes", "picture"):
            if self.choice[part] != "none":
                getattr(self, part)()
        self.extra()


def build(choice: Choice, draw: random.Random, path: Path) -> None:
    maker = Maker(choice, draw)
    maker.build()
    maker.deck.save(str(path))
