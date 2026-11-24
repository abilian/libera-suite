"""A row fitted to its content keeps the height its file has, until it changes.

Excel writes the height it measured, with its fonts. The editor measured every
such row again with its own, and a save wrote that: a workbook nobody had
touched came back with other heights (sdkjs 0049).
"""

from __future__ import annotations

import re
import time
import zipfile
from typing import TYPE_CHECKING

import pytest
from support.documents import blank_of

from libera.host import apps
from libera.host.saving import SaveRequest, save_document
from libera.host.session import SESSIONS

if TYPE_CHECKING:
    import pathlib

SHEET = "xl/worksheets/sheet1.xml"
# Two rows lower than their text needs, and one whose height was set by hand.
ROWS = (
    '<row r="1" ht="22.5"><c r="A1" t="inlineStr"><is><r><rPr><sz val="28"/></rPr>'
    "<t>one</t></r></is></c></row>"
    '<row r="2" ht="9.75"><c r="A2" t="inlineStr"><is><t>two</t></is></c></row>'
    '<row r="3" ht="33" customHeight="1"><c r="A3" t="inlineStr"><is><t>3</t></is></c></row>'
)


def heights_xlsx(path: pathlib.Path) -> None:
    blank_of(apps.TABLES, path)
    with zipfile.ZipFile(path) as z:
        parts = {n: z.read(n) for n in z.namelist()}
    sheet = parts[SHEET].decode()
    sheet = re.sub(r"<sheetFormatPr[^>]*/>", "", sheet)
    sheet, n = re.subn(
        r"<sheetData\s*/>|<sheetData>.*</sheetData>",
        f'<sheetFormatPr defaultRowHeight="17.25"/><sheetData>{ROWS}</sheetData>',
        sheet,
        flags=re.DOTALL,
    )
    assert n == 1
    parts[SHEET] = sheet.encode()
    with zipfile.ZipFile(path, "w") as z:
        for name, data in parts.items():
            z.writestr(name, data)


def saved_after(editor, change: str) -> tuple[dict[int, float], float]:
    editor.frame.evaluate(change)
    session = SESSIONS["0"]
    log = session.change_log.path
    deadline = time.monotonic() + 30
    while not (log.exists() and log.stat().st_size) and time.monotonic() < deadline:
        time.sleep(0.5)
    assert save_document(session, SaveRequest())["error"] == 0
    with zipfile.ZipFile(session.document) as z:
        sheet = z.read(SHEET).decode()
    heights = {}
    for row in re.findall(r"<row [^>]*>", sheet):
        [number] = re.findall(r' r="(\d+)"', row)
        heights[int(number)] = float(re.findall(r' ht="([\d.]+)"', row)[0])
    [default] = re.findall(r'defaultRowHeight="([\d.]+)"', sheet)
    return heights, float(default)


def test_a_save_keeps_the_heights_of_rows_nobody_changed(editor_with, tmp_path):
    book = tmp_path / "heights.xlsx"
    heights_xlsx(book)
    editor = editor_with([], book)

    # A cell of another row, so that there is something to save.
    heights, default = saved_after(
        editor,
        "() => { Asc.editor.asc_findCell('C9'); Asc.editor.asc_setCellBold(true); }",
    )

    assert {r: heights[r] for r in (1, 2, 3)} == {1: 22.5, 2: 9.75, 3: 33}
    assert default == pytest.approx(17.25)


def test_a_row_that_changes_is_fitted_again(editor_with, tmp_path):
    book = tmp_path / "heights.xlsx"
    heights_xlsx(book)
    editor = editor_with([], book)

    heights, _ = saved_after(
        editor,
        "() => { Asc.editor.asc_findCell('A2'); Asc.editor.asc_setCellFontSize(40); }",
    )

    assert heights[2] > 40
    assert (heights[1], heights[3]) == (22.5, 33)
