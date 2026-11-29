"""A tab in a cell changes no letter drawn after it, on screen.

Liberation Sans maps the tab in its Mac Roman table alone, and core's glyph
cache left the font on that table after looking one up; the text shaped next
was read through it, é as È. Core 0223 mends x2t, which prints. The editor's
own engine, sdkjs's fonts.wasm, is built upstream, and its HarfBuzz font keeps
reading through Mac Roman once a tab sent it there: control characters are
shaped as spaces instead (sdkjs 0091).
"""

from __future__ import annotations

import time
import zipfile
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    import pathlib

MAIN = "http://schemas.openxmlformats.org/spreadsheetml/2006/main"
REL = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"
ROW3 = """() => {
    const ws = Asc.editor.wb.getWorksheet();
    return [ws._getColLeft(0), ws._getRowTop(2), ws._getColLeft(1), ws._getRowTop(3)];
}"""


def _workbook(path: pathlib.Path, between: str) -> pathlib.Path:
    """Three rows of Arial 10, the first two apart by `between`."""
    texts = (f"one{between}tab", f"two{between}tabs", "Création été")
    rows = "".join(
        f'<row r="{i}"><c r="A{i}" t="inlineStr"><is><t xml:space="preserve">'
        f"{text}</t></is></c></row>"
        for i, text in enumerate(texts, 1)
    )
    parts = {
        "[Content_Types].xml": (
            '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
            '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
            '<Default Extension="xml" ContentType="application/xml"/>'
            '<Override PartName="/xl/workbook.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet.main+xml"/>'
            '<Override PartName="/xl/worksheets/sheet1.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.worksheet+xml"/>'
            '<Override PartName="/xl/styles.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.styles+xml"/>'
            "</Types>"
        ),
        "_rels/.rels": (
            '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
            f'<Relationship Id="r" Type="{REL}/officeDocument" Target="xl/workbook.xml"/>'
            "</Relationships>"
        ),
        "xl/workbook.xml": (
            f'<workbook xmlns="{MAIN}" xmlns:r="{REL}"><sheets>'
            '<sheet name="s" sheetId="1" r:id="s"/></sheets></workbook>'
        ),
        "xl/_rels/workbook.xml.rels": (
            '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
            f'<Relationship Id="s" Type="{REL}/worksheet" Target="worksheets/sheet1.xml"/>'
            f'<Relationship Id="t" Type="{REL}/styles" Target="styles.xml"/>'
            "</Relationships>"
        ),
        "xl/worksheets/sheet1.xml": (
            f'<worksheet xmlns="{MAIN}"><sheetData>{rows}</sheetData></worksheet>'
        ),
        "xl/styles.xml": (
            f'<styleSheet xmlns="{MAIN}"><fonts count="1"><font><sz val="10"/>'
            '<name val="Arial"/></font></fonts>'
            '<fills count="1"><fill><patternFill patternType="none"/></fill></fills>'
            '<borders count="1"><border/></borders><cellXfs count="1">'
            '<xf numFmtId="0" fontId="0" fillId="0" borderId="0"/></cellXfs></styleSheet>'
        ),
    }
    with zipfile.ZipFile(path, "w") as z:
        for name, text in parts.items():
            z.writestr(name, text)
    return path


def _row3(editor_with, document: pathlib.Path) -> bytes:
    """The screen's picture of the third row's first cell, once drawn."""
    editor = editor_with([], document)
    editor.frame.wait_for_function(
        "() => Asc.editor.wb && Asc.editor.wb.getWorksheet()"
    )
    x0, y0, x1, y1 = editor.frame.evaluate(ROW3)
    canvas = editor.frame.locator("#ws-canvas").bounding_box()
    assert canvas is not None
    clip = {
        "x": canvas["x"] + x0,
        "y": canvas["y"] + y0,
        "width": x1 - x0,
        "height": y1 - y0,
    }
    # Drawn when the fonts have come, which the ready signal does not wait for.
    deadline, last = time.monotonic() + 30, b""
    while time.monotonic() < deadline:
        shot = editor.page.screenshot(clip=clip)
        if shot == last:
            return shot
        last = shot
        time.sleep(1)
    return last


def test_a_tab_in_a_cell_changes_no_letter_after_it_on_screen(editor_with, tmp_path):
    tabs = _row3(editor_with, _workbook(tmp_path / "tabs.xlsx", "\t"))
    spaces = _row3(editor_with, _workbook(tmp_path / "spaces.xlsx", " "))

    assert tabs == spaces
