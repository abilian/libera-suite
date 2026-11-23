"""Hidden text (sdkjs 0031): shown with the formatting marks, kept by a save."""

from __future__ import annotations

from support.blank import DOCUMENT, edited_and_saved, with_body
from support.documents import HIDDEN_TEXT

DOC = "Asc.editor.WordControl.m_oLogicDocument"
MARKS = "(shown) => Asc.editor.put_ShowParaMarks(shown)"
# Where the caret stands at the end of the first paragraph's line, in mm.
CARET = f"""() => {{
  {DOC}.MoveCursorToStartPos();
  {DOC}.MoveCursorToEndOfLine();
  return {DOC}.Content[0].GetCurPosXY().X;
}}"""


def test_hidden_text_shows_with_the_formatting_marks(editor_with, tmp_path):
    editor = editor_with([], document=with_body(tmp_path, HIDDEN_TEXT))
    caret = []
    for marks in (False, True, False):
        editor.frame.evaluate(MARKS, marks)
        caret.append(editor.frame.evaluate(CARET))
    # The hidden word is 14 mm wide.
    assert caret[1] - caret[0] > 10
    assert abs(caret[2] - caret[0]) < 0.01
    assert editor.report()["errors"] == []


def test_the_caret_does_not_stop_in_hidden_text(editor_with, tmp_path):
    """Seven presses go from the line's start past `Shown `, its space
    included, and one letter of `end`: none is spent on the hidden word."""
    editor = editor_with([], document=with_body(tmp_path, HIDDEN_TEXT))
    editor.frame.evaluate(f"() => {DOC}.MoveCursorToStartPos()")
    editor.frame.evaluate(
        f"() => {{ for (let i = 0; i < 7; i++) {DOC}.MoveCursorRight(); }}"
    )
    editor.frame.evaluate(f"() => {DOC}.AddTextWithPr('#')")
    text = editor.frame.evaluate(f"() => {DOC}.Content[0].GetText()")
    assert text.strip() == "Shown zqxworde#nd"


def test_a_save_keeps_hidden_text(editor_with, tmp_path):
    saved = edited_and_saved(editor_with, with_body(tmp_path, HIDDEN_TEXT), DOCUMENT)
    for word in ("zqxword", "zqxtab", "zqxline"):
        assert word in saved
    assert saved.count("<w:vanish/>") >= 3
