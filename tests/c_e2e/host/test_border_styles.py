"""A border's style and size, kept by a save (sdkjs 0048)."""

from __future__ import annotations

import re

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
