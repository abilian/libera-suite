"""A workbook of a choice, with the values its formulas have."""

from __future__ import annotations

import datetime as dt
from typing import TYPE_CHECKING

import xlsxwriter
from text import LANGUAGES

if TYPE_CHECKING:
    import random
    from pathlib import Path

    from design import Choice

FORMATS = {
    "plain": "General", "thousands": "#,##0.00", "currency": '#,##0.00\\ "€"',
    "percent": "0.0%", "dates": "General",
}  # fmt: skip
ROWS = {
    "budget": 14,
    "timetable": 10,
    "invoice": 8,
    "register": 60,
    "marks": 24,
    "stock": 40,
}
FIRST = 3
WHEN = dt.datetime(2026, 1, 1)


class Maker:
    def __init__(self, choice: Choice, draw: random.Random, path: Path) -> None:
        self.choice, self.draw = choice, draw
        self.language = LANGUAGES[choice["language"]]
        # A column's width is so many digits of this font: the corpus' own too.
        font = {"font_name": choice["font"], "font_size": 10}
        options = {"default_format_properties": font}
        self.book = xlsxwriter.Workbook(str(path), options)
        self.book.set_properties({"created": WHEN, "title": self.language.heads[0]})
        self.sheet = self.book.add_worksheet(self.language.heads[0][:31])
        self.other = self.book.add_worksheet(self.language.heads[1][:31])
        self.last = FIRST + ROWS[choice["sort"]] - 1

    def look(self, **more) -> object:
        base = {"font_name": self.choice["font"], "font_size": 10}
        kind = self.choice["lines"]
        if kind == "thin":
            base["border"] = 1
        elif kind == "mixed":
            base |= {"bottom": 4, "left": 2, "right": 2, "border_color": "#1F3864"}
        return self.book.add_format(base | more)

    def set_page(self) -> None:
        sheet, paper = self.sheet, self.choice["paper"]
        sheet.set_paper(1 if paper == "letter" else 9)
        if paper == "a4-landscape":
            sheet.set_landscape()
        if self.choice["fit"] == "one-wide":
            sheet.fit_to_pages(1, 0)
        elif self.choice["fit"] == "scaled":
            sheet.set_print_scale(80)
        kind = self.choice["print"]
        if kind == "titles":
            sheet.repeat_rows(FIRST - 1)
        elif kind == "area":
            sheet.print_area(0, 0, self.last + 2, 4)
        elif kind == "heads":
            sheet.set_header("&C&A")
            sheet.set_footer("&L&F&R&P / &N")
        if self.language.rtl:
            sheet.right_to_left()

    def set_view(self) -> None:
        kind = self.choice["view"]
        if kind == "frozen":
            self.sheet.freeze_panes(FIRST, 1)
        elif kind == "filter":
            self.sheet.autofilter(FIRST - 1, 0, self.last, 4)
        elif kind == "hidden":
            self.sheet.set_row(FIRST + 2, None, None, {"hidden": True})
            self.sheet.set_column(5, 5, None, None, {"hidden": True})

    def heads(self) -> None:
        sheet, words = self.sheet, self.language.words
        sheet.set_column(0, 0, 22)
        sheet.set_column(1, 4, 13)
        title = self.look(bold=True, font_size=16, border=0, bottom=0, left=0, right=0)
        if self.choice["cells"] == "merged":
            sheet.merge_range(0, 0, 0, 4, self.language.heads[0], title)
        else:
            sheet.write(0, 0, self.language.heads[0], title)
        more = {"bold": True, "bg_color": "#CFE3DA"}
        if self.choice["cells"] == "turned":
            more["rotation"] = 45
        for x, text in enumerate((words[0], words[7], words[8], words[6], words[1])):
            sheet.write(FIRST - 1, x, text, self.look(**more))

    def rows(self) -> None:
        sheet, words = self.sheet, self.language.words
        number = self.look(num_format=FORMATS[self.choice["numbers"]])
        kinds = {"numbers": number, "date": self.look(num_format="dd/mm/yyyy")}
        self.values: list[tuple[float, float]] = []
        for y in range(FIRST, self.last + 1):
            banded = self.choice["lines"] == "filled" and y % 2
            fill = {"bg_color": "#F3EFE4"} if banded else {}
            name = self.look(text_wrap=self.choice["cells"] == "wrapped", **fill)
            text = words[2 + y % 4]
            if self.choice["cells"] == "wrapped":
                text = self.language.sentences[y % 8]
            sheet.write(y, 0, text, name)
            small = self.choice["numbers"] == "percent"
            pair = tuple(
                self.draw.randrange(1, 1000) / (1000 if small else 1) for _ in range(2)
            )
            self.values.append(pair)
            for x, value in enumerate(pair, 1):
                sheet.write_number(y, x, value, number)
            if self.choice["numbers"] == "dates":
                sheet.write_datetime(y, 3, WHEN + dt.timedelta(days=y), kinds["date"])
            else:
                sheet.write_number(y, 3, sum(pair), number)
            self.formula(y, pair, number)
        total = self.look(bold=True, top=1, num_format=FORMATS[self.choice["numbers"]])
        sheet.write(self.last + 1, 0, words[6], total)
        for x in (1, 2):
            column = "BC"[x - 1]
            sheet.write_formula(
                self.last + 1, x, f"=SUM({column}{FIRST + 1}:{column}{self.last + 1})",
                total, sum(v[x - 1] for v in self.values),
            )  # fmt: skip

    def formula(self, y: int, pair: tuple[float, float], look) -> None:
        kind, row, (a, b) = self.choice["formulas"], y + 1, pair
        name = self.language.heads[1][:31].replace("'", "''")
        text, value = {
            "sums": (f"=B{row}+C{row}", a + b),
            "conditions": (f"=IF(B{row}>C{row},B{row},-C{row})", a if a > b else -b),
            "lookups": (
                f"=VLOOKUP({y % 4 + 1},'{name}'!$A$1:$B$4,2,FALSE)",
                (y % 4 + 1) * 11,
            ),
            "other-sheet": (f"=B{row}*'{name}'!$B$1", a * 11),
        }[kind]
        self.sheet.write_formula(y, 4, text, look, value)

    def rule(self) -> None:
        kind = self.choice["rule"]
        if kind == "none":
            return
        self.sheet.conditional_format(
            FIRST, 1, self.last, 1,
            {
                "bar": {"type": "data_bar", "data_bar_2010": True, "bar_color": "#5B9BD5"},
                "scale": {"type": "3_color_scale"},
                "values": {
                    "type": "cell", "criteria": ">", "value": f"$C${FIRST + 1}",
                    "format": self.book.add_format({"bg_color": "#FFC7CE", "font_color": "#9C0006"}),
                },
            }[kind],
        )  # fmt: skip

    def chart(self) -> None:
        kind = self.choice["chart"]
        if kind == "none":
            return
        chart = self.book.add_chart({"type": kind})
        sheet, until = self.language.heads[0][:31], min(self.last, FIRST + 5)
        for column in (1,) if kind == "pie" else (1, 2):
            chart.add_series({
                "name": [sheet, FIRST - 1, column],
                "categories": [sheet, FIRST, 0, until, 0],
                "values": [sheet, FIRST, column, until, column],
            })
        font = {"name": self.choice["font"]}
        chart.set_title({"name": self.language.heads[1], "name_font": font})
        chart.set_legend({"position": "bottom", "font": font})
        if kind != "pie":
            chart.set_x_axis({"num_font": font})
            chart.set_y_axis({"num_font": font})
        self.sheet.insert_chart(self.last + 3, 0, chart)

    def build(self) -> None:
        for y in range(4):
            self.other.write_number(y, 0, y + 1)
            self.other.write_number(y, 1, (y + 1) * 11)
        self.set_page()
        self.heads()
        self.rows()
        self.rule()
        self.chart()
        self.set_view()
        self.book.close()


def build(choice: Choice, draw: random.Random, path: Path) -> None:
    Maker(choice, draw, path).build()
