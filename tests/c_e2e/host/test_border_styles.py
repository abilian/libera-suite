"""A border's style and size, kept by a save (sdkjs 0048), and drawn."""

from __future__ import annotations

import re
import time

from support import render
from support.blank import DOCUMENT, edited_and_saved, with_body

STYLES = ("double", "dotted", "dashed", "thick", "thinThickSmallGap", "wave")


def border(style: str) -> str:
    return f'w:val="{style}" w:sz="12" w:space="1" w:color="FF0000"'


def test_a_save_keeps_border_styles(editor_with, tmp_path):
    """Every one was saved as a single line. A double border's size is the
    room its two lines and their gap take (sdkjs 0080), and the file's again
    when saved."""
    paragraphs = "".join(
        f"<w:p><w:pPr><w:pBdr><w:bottom {border(style)}/></w:pBdr></w:pPr>"
        f"<w:r><w:t>{style}</w:t></w:r></w:p>"
        for style in STYLES
    )
    table = (
        f'<w:tbl><w:tblPr><w:tblW w:w="5000" w:type="dxa"/><w:tblBorders>'
        f"<w:top {border('double')}/><w:bottom {border('dashed')}/></w:tblBorders>"
        '</w:tblPr><w:tblGrid><w:gridCol w:w="5000"/></w:tblGrid><w:tr><w:tc><w:tcPr>'
        f'<w:tcW w:w="5000" w:type="dxa"/><w:tcBorders><w:left {border("dotted")}/>'
        "</w:tcBorders></w:tcPr><w:p/></w:tc></w:tr></w:tbl><w:p/>"
    )
    saved = edited_and_saved(
        editor_with, with_body(tmp_path, paragraphs + table), DOCUMENT
    )
    tags = re.findall(r"<w:(?:top|bottom|left) [^>]*/>", saved)
    assert [re.search(r'w:sz="(\d+)"', tag)[1] for tag in tags] == ["12"] * len(tags)
    found = re.findall(r'<w:(top|bottom|left) w:val="(\w+)"', saved)
    assert found[: len(STYLES)] == [("bottom", style) for style in STYLES]
    assert found[len(STYLES) :] == [
        ("top", "double"),
        ("bottom", "dashed"),
        ("left", "dotted"),
    ]


def test_a_double_border_is_two_lines_on_screen(editor_with, tmp_path):
    """Word draws a double border as two lines with a gap between them; the
    editor drew one line three times as wide, the room the two take (sdkjs
    0080 drew the two in a PDF only)."""
    body = (
        f"<w:p><w:pPr><w:pBdr><w:bottom {border('double')}/></w:pBdr></w:pPr>"
        "<w:r><w:t>double</w:t></w:r></w:p>"
    )
    editor = editor_with([], document=with_body(tmp_path, body))
    shot = tmp_path / "page.png"

    deadline = time.monotonic() + 30
    lines: list[list[int]] = []
    while time.monotonic() < deadline:
        editor.frame.locator("#id_main_view").screenshot(path=str(shot))
        rows = render.red_rows(str(shot))
        lines = [[]]
        for y, count in enumerate(rows):
            if count > 100:
                lines[-1].append(y)
            elif lines[-1]:
                lines.append([])
        lines = [line for line in lines if line]
        if lines:
            break
        time.sleep(1)

    assert len(lines) == 2, lines
