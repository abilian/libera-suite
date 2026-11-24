"""`w:kern`, kept by a save (sdkjs 0046)."""

from __future__ import annotations

import re

from support.blank import DOCUMENT, edited_and_saved, with_body


def test_a_save_keeps_kerning(editor_with, tmp_path):
    body = (
        '<w:p><w:r><w:rPr><w:kern w:val="28"/></w:rPr><w:t>Zqx</w:t></w:r></w:p>'
        '<w:p><w:r><w:rPr><w:kern w:val="0"/></w:rPr><w:t>Zqy</w:t></w:r></w:p>'
    )
    saved = edited_and_saved(editor_with, with_body(tmp_path, body), DOCUMENT)
    assert re.findall(r'<w:kern w:val="(\d+)"', saved) == ["28", "0"]
