# /// script
# requires-python = ">=3.12"
# dependencies = ["python-pptx==1.0.2"]
# ///
"""Consulting decks, as people make them with care (tier 3 of the plan).

    uv run build/corpus/decks.py FOLDER

Ten decks of eight to ten slides, invented, CC0: an action title on every
slide, a tracker of its sections, a source under each chart; executive
summaries, columns with one highlighted, a bridge, a 2x2 of bubbles, a table of
Harvey balls, chevrons, a plan as a Gantt, tiles of numbers, lines with
callouts, next steps. Written here with their data, then opened and saved by
PowerPoint on the Windows builder (office/save-pptx.ps1), so that what is
scored is what PowerPoint writes. The fonts are Arial and Georgia, which both
sides have.
"""

from __future__ import annotations

import random
import sys
from pathlib import Path

from pptx import Presentation
from pptx.chart.data import BubbleChartData, CategoryChartData
from pptx.dml.color import RGBColor
from pptx.enum.chart import XL_CHART_TYPE, XL_LABEL_POSITION, XL_LEGEND_POSITION
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.util import Emu, Pt

INK = RGBColor(0x1F, 0x2A, 0x44)
ACCENT = RGBColor(0x00, 0x6E, 0x8C)
HIGHLIGHT = RGBColor(0xE0, 0x7A, 0x1F)
GREY = RGBColor(0xA6, 0xA6, 0xA6)
PALE = RGBColor(0xEE, 0xF1, 0xF5)
WHITE = RGBColor(0xFF, 0xFF, 0xFF)
SERIF, SANS = "Georgia", "Arial"
W, H = Emu(12192000), Emu(6858000)  # 16:9
LEFT = Emu(457200)
WIDTH = W - 2 * LEFT

TOPICS = [
    (
        "Entering the northern market",
        "a regional bakery chain",
        ["Market", "Options", "Plan"],
    ),
    (
        "Taking 12 % out of operating costs",
        "a freight railway",
        ["Baseline", "Levers", "Roadmap"],
    ),
    (
        "Pricing the new service tiers",
        "a software company",
        ["Customers", "Prices", "Launch"],
    ),
    ("Halving customer churn", "a mobile network", ["Diagnosis", "Actions", "Impact"]),
    (
        "A sustainability roadmap to 2035",
        "a packaging maker",
        ["Footprint", "Levers", "Targets"],
    ),
    (
        "Redesigning the field organisation",
        "a utility",
        ["Today", "Design", "Transition"],
    ),
    (
        "Screening acquisition targets",
        "a food distributor",
        ["Criteria", "Long list", "Short list"],
    ),
    ("Doubling online sales", "a furniture retailer", ["Funnel", "Levers", "Plan"]),
    (
        "Resilient supply for 2027",
        "an electronics assembler",
        ["Risks", "Options", "Choices"],
    ),
    ("Growth beyond the core", "a regional bank", ["Core", "Adjacencies", "Bets"]),
]
REGIONS = ["North", "South", "East", "West", "Centre", "Coast"]
LEVERS = [
    "Procurement",
    "Energy",
    "Maintenance",
    "Network",
    "Overheads",
    "Fleet",
    "Digital",
    "Pricing",
]


def run_font(run, size, bold=False, colour=INK, face=SANS):
    run.font.size = Pt(size)
    run.font.bold = bold
    run.font.name = face
    run.font.color.rgb = colour


def text(
    slide,
    x,
    y,
    w,
    h,
    lines,
    size=14,
    colour=INK,
    bold=False,
    align=PP_ALIGN.LEFT,
    face=SANS,
):
    """A box of lines; a line may be (lead, rest), its lead in bold."""
    box = slide.shapes.add_textbox(x, y, w, h)
    frame = box.text_frame
    frame.word_wrap = True
    for i, line in enumerate(lines):
        p = frame.paragraphs[0] if i == 0 else frame.add_paragraph()
        p.alignment = align
        p.space_after = Pt(6)
        parts = line if isinstance(line, tuple) else (None, line)
        if parts[0]:
            run_font(p.add_run(), size, True, colour, face)
            p.runs[-1].text = parts[0] + " "
        run_font(p.add_run(), size, bold, colour, face)
        p.runs[-1].text = parts[1]
    return box


def rect(slide, shape, x, y, w, h, fill, line=None):
    s = slide.shapes.add_shape(shape, x, y, w, h)
    s.fill.solid()
    s.fill.fore_color.rgb = fill
    if line is None:
        s.line.fill.background()
    else:
        s.line.color.rgb = line
    s.shadow.inherit = False
    return s


class Deck:
    def __init__(self, n: int):
        self.draw = random.Random(n)
        self.title, self.client, self.sections = TOPICS[n]
        self.prs = Presentation()
        self.prs.slide_width, self.prs.slide_height = W, H
        self.blank = self.prs.slide_layouts[6]
        self.page = 0

    def slide(self, section: int, action: str):
        """A slide: its action title, the tracker of sections, its number."""
        s = self.prs.slides.add_slide(self.blank)
        self.page += 1
        text(
            s,
            LEFT,
            Emu(380000),
            WIDTH - Emu(2600000),
            Emu(900000),
            [action],
            22,
            INK,
            face=SERIF,
        )
        x = W - LEFT - Emu(2400000)
        for i, name in enumerate(self.sections):
            c = rect(
                s,
                MSO_SHAPE.CHEVRON if i else MSO_SHAPE.PENTAGON,
                x + i * Emu(800000),
                Emu(400000),
                Emu(820000),
                Emu(260000),
                ACCENT if i == section else PALE,
            )
            c.text_frame.text = name
            c.text_frame.word_wrap = False
            c.text_frame.margin_left = c.text_frame.margin_right = Emu(90000)
            run_font(
                c.text_frame.paragraphs[0].runs[0],
                8,
                i == section,
                WHITE if i == section else INK,
            )
        line = s.shapes.add_connector(1, LEFT, Emu(1250000), W - LEFT, Emu(1250000))
        line.line.color.rgb = INK
        line.line.width = Pt(0.75)
        text(
            s,
            W - LEFT - Emu(600000),
            H - Emu(450000),
            Emu(600000),
            Emu(300000),
            [str(self.page)],
            9,
            GREY,
            align=PP_ALIGN.RIGHT,
        )
        return s

    def source(self, s, what: str):
        text(
            s,
            LEFT,
            H - Emu(450000),
            Emu(8000000),
            Emu(300000),
            [f"Source: {what}; team analysis"],
            9,
            GREY,
        )

    def numbers(self, count, low, high):
        return [round(self.draw.uniform(low, high), 1) for _ in range(count)]

    # The slides --------------------------------------------------------------

    def cover(self):
        s = self.prs.slides.add_slide(self.blank)
        rect(s, MSO_SHAPE.RECTANGLE, 0, 0, W, H, INK)
        rect(
            s,
            MSO_SHAPE.RECTANGLE,
            LEFT,
            Emu(2900000),
            Emu(1200000),
            Emu(60000),
            HIGHLIGHT,
        )
        text(
            s,
            LEFT,
            Emu(1500000),
            Emu(9000000),
            Emu(1300000),
            [self.title],
            40,
            WHITE,
            face=SERIF,
        )
        text(
            s,
            LEFT,
            Emu(3100000),
            Emu(9000000),
            Emu(800000),
            [f"Discussion document for {self.client}", "Steering committee, spring"],
            16,
            WHITE,
        )

    def summary(self):
        s = self.slide(
            0, f"{self.title} is within reach, if three choices are made this quarter"
        )
        leads = [
            "The case is there.",
            "Three levers carry most of it.",
            "The first year funds itself.",
            "Execution is the risk.",
        ]
        rests = [
            f"The opportunity is worth {self.draw.randint(40, 90)} million a year by year three, against {self.draw.randint(10, 30)} million of investment.",
            f"{LEVERS[0]}, {LEVERS[3].lower()} and {LEVERS[6].lower()} make up {self.draw.randint(60, 80)} % of the value; the rest is spread thin.",
            f"Quick wins of {self.draw.randint(5, 15)} million cover the first year's costs, if they start in the next quarter.",
            f"{self.draw.randint(3, 6)} programmes run at once; one owner each, and a monthly review, are what the plan asks for.",
        ]
        text(
            s,
            LEFT,
            Emu(1500000),
            WIDTH,
            Emu(4500000),
            list(zip(leads, rests, strict=True)),
            16,
        )

    def columns(self):
        regions = REGIONS[: self.draw.randint(4, 6)]
        values = self.numbers(len(regions), 20, 90)
        best = values.index(max(values))
        s = self.slide(
            0,
            f"{regions[best]} leads, with {max(values):.0f} million: twice the smallest",
        )
        data = CategoryChartData()
        data.categories = regions
        data.add_series("Revenue, millions", values)
        chart = s.shapes.add_chart(
            XL_CHART_TYPE.COLUMN_CLUSTERED,
            LEFT,
            Emu(1450000),
            Emu(7400000),
            Emu(4500000),
            data,
        ).chart
        chart.has_legend = False
        plot = chart.plots[0]
        plot.gap_width = 60
        plot.has_data_labels = True
        plot.data_labels.number_format = "0"
        plot.data_labels.number_format_is_linked = False
        plot.data_labels.position = XL_LABEL_POSITION.OUTSIDE_END
        series = plot.series[0]
        series.format.fill.solid()
        series.format.fill.fore_color.rgb = GREY
        point = series.points[best]
        point.format.fill.solid()
        point.format.fill.fore_color.rgb = ACCENT
        chart.value_axis.visible = False
        chart.value_axis.has_major_gridlines = False
        rect(
            s,
            MSO_SHAPE.RECTANGLE,
            Emu(8100000),
            Emu(1450000),
            Emu(3600000),
            Emu(4500000),
            PALE,
        )
        text(
            s,
            Emu(8250000),
            Emu(1600000),
            Emu(3300000),
            Emu(4200000),
            [
                ("What it says", ""),
                f"{regions[best]} grew fastest, on new stores.",
                "The two smallest share one depot.",
                "Prices are the same everywhere.",
            ],
            13,
        )
        self.source(s, "annual accounts")

    def bridge(self):
        levers = self.draw.sample(LEVERS, 5)
        start = self.draw.randint(300, 400)
        steps = [-self.draw.randint(5, 30) for _ in levers]
        end = start + sum(steps)
        s = self.slide(
            1, f"Five levers take {start - end} million out, from {start} to {end}"
        )
        bases, falls = [start], [0]
        level = start
        for step in steps:
            level += step
            bases.append(level)
            falls.append(-step)
        bases.append(0)
        falls.append(0)
        totals = [start] + [0] * len(levers) + [end]
        data = CategoryChartData()
        data.categories = ["Today", *levers, "Target"]
        data.add_series("Base", [0, *bases[1:-1], 0])
        data.add_series("Total", totals)
        data.add_series("Saving", falls)
        chart = s.shapes.add_chart(
            XL_CHART_TYPE.COLUMN_STACKED, LEFT, Emu(1450000), WIDTH, Emu(4600000), data
        ).chart
        chart.has_legend = False
        chart.plots[0].gap_width = 40
        base, total, saving = chart.plots[0].series
        base.format.fill.background()
        total.format.fill.solid()
        total.format.fill.fore_color.rgb = INK
        saving.format.fill.solid()
        saving.format.fill.fore_color.rgb = HIGHLIGHT
        for series, colour in ((total, WHITE), (saving, INK)):
            series.data_labels.show_value = True
            series.data_labels.font.color.rgb = colour
            series.data_labels.number_format = '0;-0;""'
            series.data_labels.number_format_is_linked = False
            series.data_labels.font.size = Pt(11)
        chart.value_axis.visible = False
        chart.value_axis.has_major_gridlines = False
        chart.category_axis.tick_labels.font.size = Pt(11)
        self.source(s, "cost base, last year")

    def matrix(self):
        s = self.slide(1, "Two options are both attractive and within our strengths")
        data = BubbleChartData()
        for name in self.draw.sample(
            ["Build", "Buy", "Partner", "License", "Franchise", "Wait"], 5
        ):
            series = data.add_series(name)
            series.add_data_point(
                self.draw.uniform(1, 9),
                self.draw.uniform(1, 9),
                self.draw.uniform(2, 8),
            )
        chart = s.shapes.add_chart(
            XL_CHART_TYPE.BUBBLE,
            LEFT + Emu(600000),
            Emu(1450000),
            Emu(7000000),
            Emu(4500000),
            data,
        ).chart
        chart.has_legend = True
        chart.legend.position = XL_LEGEND_POSITION.RIGHT
        chart.legend.include_in_layout = False
        for axis, name in (
            (chart.value_axis, "Attractiveness"),
            (chart.category_axis, "Ability to win"),
        ):
            axis.minimum_scale, axis.maximum_scale = 0, 10
            axis.has_major_gridlines = False
            axis.has_title = True
            axis.axis_title.text_frame.text = name
        line = s.shapes.add_connector(
            1, Emu(4650000), Emu(1600000), Emu(4650000), Emu(5600000)
        )
        line.line.dash_style = 4
        line.line.color.rgb = GREY
        text(
            s,
            Emu(8300000),
            Emu(1600000),
            Emu(3400000),
            Emu(4000000),
            [
                ("Top right:", "pursue now."),
                ("Top left:", "build the capability first."),
                ("Bottom:", "keep watching."),
            ],
            13,
        )
        self.source(s, "interviews, market data")

    def harvey(self):
        options = self.draw.sample(
            ["Build", "Buy", "Partner", "License", "Franchise"], 4
        )
        criteria = ["Value", "Speed", "Risk", "Capital", "Fit"]
        s = self.slide(1, f"{options[0]} scores best on the criteria that matter most")
        rows, cols = len(options) + 1, len(criteria) + 1
        x, y, cw, rh = LEFT, Emu(1500000), Emu(1800000), Emu(800000)
        table = s.shapes.add_table(rows, cols, x, y, cw * cols, rh * rows).table
        for c, name in enumerate(["Option", *criteria]):
            cell = table.cell(0, c)
            cell.text = name
            cell.fill.solid()
            cell.fill.fore_color.rgb = INK
            run_font(cell.text_frame.paragraphs[0].runs[0], 12, True, WHITE)
        for r, option in enumerate(options, 1):
            table.cell(r, 0).text = option
            run_font(table.cell(r, 0).text_frame.paragraphs[0].runs[0], 12, True)
            for c in range(1, cols):
                cell = table.cell(r, c)
                cell.fill.solid()
                cell.fill.fore_color.rgb = WHITE if r % 2 else PALE
                quarters = self.draw.randint(0, 4)
                cx, cy, d = (
                    x + cw * c + cw // 2 - Emu(170000),
                    y + rh * r + rh // 2 - Emu(170000),
                    Emu(340000),
                )
                ring = rect(s, MSO_SHAPE.OVAL, cx, cy, d, d, WHITE, INK)
                ring.line.width = Pt(1)
                if quarters == 4:
                    rect(s, MSO_SHAPE.OVAL, cx, cy, d, d, INK)
                elif quarters:
                    pie = rect(s, MSO_SHAPE.PIE, cx, cy, d, d, INK)
                    pie.adjustments[0] = -90.0
                    pie.adjustments[1] = -90.0 + 90 * quarters
        self.source(s, "team assessment")

    def chevrons(self):
        steps = ["Diagnose", "Design", "Pilot", "Roll out", "Sustain"]
        s = self.slide(2, "Five steps over eighteen months, each with its own gate")
        width = WIDTH // len(steps)
        for i, step in enumerate(steps):
            c = rect(
                s,
                MSO_SHAPE.CHEVRON if i else MSO_SHAPE.PENTAGON,
                LEFT + width * i,
                Emu(1600000),
                width + Emu(60000),
                Emu(700000),
                ACCENT if i < 2 else INK,
            )
            c.text_frame.text = step
            run_font(c.text_frame.paragraphs[0].runs[0], 14, True, WHITE)
            text(
                s,
                LEFT + width * i + Emu(150000),
                Emu(2500000),
                width - Emu(250000),
                Emu(3000000),
                [
                    f"Months {i * 4 + 1}-{i * 4 + 4}",
                    "Owner named",
                    f"{self.draw.randint(2, 6)} workstreams",
                    "Gate: steering committee",
                ],
                12,
            )
        self.source(s, "team plan")

    def gantt(self):
        tasks = ["Baseline", "Quick wins", "Pilot", "Systems", "Roll-out", "Review"]
        s = self.slide(2, "The plan front-loads the quick wins, which fund the rest")
        months, x0, y0 = 12, LEFT + Emu(2200000), Emu(1600000)
        cell = (WIDTH - Emu(2200000)) // months
        for m in range(months):
            text(
                s,
                x0 + cell * m,
                y0,
                cell,
                Emu(300000),
                [f"M{m + 1}"],
                10,
                GREY,
                align=PP_ALIGN.CENTER,
            )
        for i, task in enumerate(tasks):
            y = y0 + Emu(450000) + i * Emu(620000)
            text(s, LEFT, y, Emu(2100000), Emu(400000), [task], 13, bold=True)
            start = min(i * 2, months - 3)
            length = self.draw.randint(2, months - start)
            bar = rect(
                s,
                MSO_SHAPE.ROUNDED_RECTANGLE,
                x0 + cell * start,
                y + Emu(60000),
                cell * length,
                Emu(300000),
                HIGHLIGHT if i == 1 else ACCENT,
            )
            bar.adjustments[0] = 0.3
            if i == 2:
                rect(
                    s,
                    MSO_SHAPE.DIAMOND,
                    x0 + cell * (start + length) - Emu(150000),
                    y + Emu(40000),
                    Emu(340000),
                    Emu(340000),
                    INK,
                )
        self.source(s, "team plan")

    def tiles(self):
        s = self.slide(2, "What success looks like in year three")
        names = ["Revenue", "Margin", "Customers", "Cost to serve"]
        values = [
            f"+{self.draw.randint(10, 40)} %",
            f"{self.draw.randint(8, 20)} %",
            f"{self.draw.randint(1, 9)}.{self.draw.randint(0, 9)} m",
            f"-{self.draw.randint(5, 25)} %",
        ]
        width = (WIDTH - Emu(300000) * 3) // 4
        for i, (name, value) in enumerate(zip(names, values, strict=True)):
            x = LEFT + i * (width + Emu(300000))
            rect(s, MSO_SHAPE.RECTANGLE, x, Emu(1700000), width, Emu(2600000), PALE)
            rect(s, MSO_SHAPE.RECTANGLE, x, Emu(1700000), width, Emu(80000), ACCENT)
            text(
                s,
                x,
                Emu(2100000),
                width,
                Emu(1000000),
                [value],
                40,
                ACCENT,
                True,
                PP_ALIGN.CENTER,
                SERIF,
            )
            text(
                s,
                x,
                Emu(3300000),
                width,
                Emu(800000),
                [name, "against today"],
                13,
                align=PP_ALIGN.CENTER,
            )
        self.source(s, "business case")

    def trend(self):
        years = [str(y) for y in range(2019, 2027)]
        ours = [
            round(100 * 1.04**i + self.draw.uniform(-4, 4)) for i in range(len(years))
        ]
        market = [
            round(100 * 1.07**i + self.draw.uniform(-3, 3)) for i in range(len(years))
        ]
        s = self.slide(0, "The market has grown faster than we have since 2021")
        data = CategoryChartData()
        data.categories = years
        data.add_series("Market", market)
        data.add_series("Us", ours)
        chart = s.shapes.add_chart(
            XL_CHART_TYPE.LINE_MARKERS,
            LEFT,
            Emu(1450000),
            Emu(8200000),
            Emu(4500000),
            data,
        ).chart
        chart.has_legend = True
        chart.legend.position = XL_LEGEND_POSITION.TOP
        chart.legend.include_in_layout = False
        chart.value_axis.has_major_gridlines = True
        chart.value_axis.major_gridlines.format.line.color.rgb = PALE
        for series, colour in zip(chart.plots[0].series, (GREY, ACCENT), strict=True):
            series.format.line.color.rgb = colour
            series.format.line.width = Pt(2.5)
            series.smooth = False
        call = rect(
            s,
            MSO_SHAPE.RECTANGULAR_CALLOUT,
            Emu(8900000),
            Emu(2000000),
            Emu(2700000),
            Emu(1200000),
            WHITE,
            ACCENT,
        )
        call.text_frame.text = f"Gap of {market[-1] - ours[-1]} points in 2026"
        run_font(call.text_frame.paragraphs[0].runs[0], 13, True, ACCENT)
        call.text_frame.vertical_anchor = MSO_ANCHOR.MIDDLE
        self.source(s, "industry association; annual accounts")

    def next_steps(self):
        s = self.slide(2, "Next steps: four decisions for the committee today")
        rows = [
            ("Decision", "Owner", "By"),
            ("Confirm the target", "Chief executive", "Today"),
            ("Name the programme owners", "Executive team", "2 weeks"),
            ("Release the first year's budget", "Finance", "1 month"),
            ("Start the quick wins", "Operations", "1 month"),
        ]
        table = s.shapes.add_table(
            len(rows), 3, LEFT, Emu(1600000), WIDTH, Emu(500000) * len(rows)
        ).table
        table.columns[0].width = Emu(6500000)
        for r, row in enumerate(rows):
            for c, value in enumerate(row):
                cell = table.cell(r, c)
                cell.text = ("☐ " if r and c == 0 else "") + value
                cell.fill.solid()
                cell.fill.fore_color.rgb = (
                    INK if r == 0 else (PALE if r % 2 == 0 else WHITE)
                )
                run_font(
                    cell.text_frame.paragraphs[0].runs[0],
                    14,
                    r == 0,
                    WHITE if r == 0 else INK,
                )
                cell.vertical_anchor = MSO_ANCHOR.MIDDLE

    def build(self) -> Presentation:
        self.cover()
        self.summary()
        middle = [
            self.columns,
            self.trend,
            self.bridge,
            self.matrix,
            self.harvey,
            self.chevrons,
            self.gantt,
            self.tiles,
        ]
        for make in self.draw.sample(middle, self.draw.randint(5, 7)):
            make()
        self.next_steps()
        return self.prs


def theme_fonts(prs: Presentation) -> None:
    """The template's theme says Calibri: Georgia and Arial, as on the slides."""
    master = prs.slide_masters[0]
    theme = next(
        r.target_part for r in master.part.rels.values() if r.reltype.endswith("/theme")
    )
    calibri = b'<a:latin typeface="Calibri"/>'
    # The first is the headings' font, the rest the body's.
    xml = theme.blob.replace(calibri, f'<a:latin typeface="{SERIF}"/>'.encode(), 1)
    xml = xml.replace(calibri, f'<a:latin typeface="{SANS}"/>'.encode())
    theme._blob = xml


def main(folder: Path) -> None:
    folder.mkdir(parents=True, exist_ok=True)
    for n in range(len(TOPICS)):
        prs = Deck(n).build()
        theme_fonts(prs)
        prs.save(folder / f"pt{n + 1:02}.pptx")
    print(len(TOPICS), "decks in", folder)


if __name__ == "__main__":
    main(Path(sys.argv[1]))
