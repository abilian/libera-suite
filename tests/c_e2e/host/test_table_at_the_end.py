"""A document that ends with a table (sdkjs 0040): the paragraph it is given is
where text can be typed after the table, and is saved."""

from __future__ import annotations

from support.blank import DOCUMENT, edited_and_saved, with_body

DOC = "Asc.editor.WordControl.m_oLogicDocument"
TABLE = (
    '<w:tbl><w:tblPr><w:tblW w:w="5000" w:type="dxa"/></w:tblPr><w:tblGrid>'
    '<w:gridCol w:w="5000"/></w:tblGrid><w:tr><w:tc><w:p><w:r><w:t>Zqxcell</w:t>'
    "</w:r></w:p></w:tc></w:tr></w:tbl>"
)


def test_text_typed_after_the_last_table_is_saved(editor_with, tmp_path):
    """The host merges the edits into a document x2t opens itself, so both
    must have given it the same paragraph."""
    document = with_body(tmp_path, TABLE)

    def at_the_end(*args, **kwargs):
        editor = editor_with(*args, **kwargs)
        editor.frame.evaluate(f"() => {DOC}.MoveCursorToEndPos()")
        editor.frame.evaluate(f"() => {DOC}.AddTextWithPr('Zqxafter')")
        return editor

    saved = edited_and_saved(at_the_end, document, DOCUMENT)
    end = saved.index("</w:tbl>")
    assert "Zqxcell" in saved[:end]
    assert "Zqxafter" in saved[end:]
