"""Pictures in balanced columns stay with their paragraph."""

from __future__ import annotations

import shutil

from support import repo_root

DATA = repo_root() / "tests/b_integration/host/data"

WHERE = """() => {
    const d = Asc.editor.WordControl.m_oLogicDocument;
    const found = [];
    d.Content.forEach(e => e.GetAllDrawingObjects && e.GetAllDrawingObjects([]).forEach(o => {
        const p = o.Get_ParentParagraph();
        const of = [...Array(p.GetPagesCount()).keys()].filter(i => !p.IsEmptyPage(i));
        found.push({middle: o.X + o.Extent.W / 2, width: d.Pages[o.PageNum].Width,
            columns: of.map(i => p.GetAbsoluteColumn(i)), bottom: o.Y + o.Extent.H,
            limit: d.Pages[o.PageNum].YLimit});
    }));
    return {pages: d.Pages.length, found: found};
}"""


def test_a_picture_is_in_the_column_of_its_paragraph(editor_with, tmp_path):
    """Placed for one height of the columns, it went to the first and made
    them shorter; placed for that, to the second, where its paragraph is, and
    they were taller again. The third round was the last, and in the first
    (the corpus's do08: sdkjs 0062)."""
    document = tmp_path / "columns-picture.docx"
    shutil.copyfile(DATA / "columns-picture.docx", document)
    editor = editor_with([], document)

    found = editor.frame.evaluate(WHERE)

    assert found["pages"] == 2  # as in Word
    (picture,) = found["found"]
    # In the second of two columns, beside its paragraph, and not under the page
    assert picture["middle"] > picture["width"] / 2
    assert picture["columns"] == [1]
    assert picture["bottom"] <= picture["limit"]
