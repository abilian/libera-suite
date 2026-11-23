"""A form made in the Words editor, with the tools sdkjs-forms brings.

A form is a PDF of Euro-Office's own, carrying the .docx it was made from:
it opens in the Words editor, not the PDF editor, and saves as a PDF with
its fields and the .docx inside again (notes/plans/release-0.8.md, item E).
Its fields are ordinary AcroForm fields, which the PDF editor fills in.
"""

from __future__ import annotations

import re
import shutil

import pytest

from libera import payload as payload_mod
from libera.host import apps

# What three of the Forms tab's buttons do (FormsTab.js, onControlsSelect).
ADD = (
    (
        "() => { const p = new AscCommon.CContentControlPr();"
        " p.put_TextFormPr(new AscCommon.CSdtTextFormPr());"
        " p.put_FormPr(new AscCommon.CSdtFormPr());"
        " Asc.editor.asc_AddContentControlTextForm(p); }"
    ),
    (
        "() => Asc.editor.asc_AddContentControlCheckBox("
        "new AscCommon.CSdtCheckBoxPr(), new AscCommon.CSdtFormPr())"
    ),
    (
        "() => Asc.editor.asc_AddContentControlList("
        "false, undefined, new AscCommon.CSdtFormPr())"
    ),
)
FORMS = "() => Asc.editor.asc_isSupportFeature('forms')"


@pytest.fixture
def blank_form(tmp_path):
    """The payload's blank form, which File > New > Form starts from."""
    blank = payload_mod.resolve().root / "empty" / "new.pdf"
    if not apps.is_form(blank):
        pytest.skip("this payload has no blank form")
    form = tmp_path / "Form.pdf"
    shutil.copyfile(blank, form)
    return form


def test_a_form_opens_in_the_words_editor_with_its_tools(editor_with, blank_form):
    editor = editor_with([], document=blank_form)

    assert "documenteditor" in editor.frame.url
    assert editor.report()["errors"] == []
    # The Forms tab, and the API under it, come with sdkjs-forms alone.
    assert editor.frame.evaluate(FORMS), "sdkjs is built without sdkjs-forms"


def test_fields_added_save_as_a_form_the_pdf_editor_fills_in(editor_with, blank_form):
    """A text field, a checkbox and a list, saved with the editor's own Save:
    still a form, which opens in Words again, its three fields AcroForm
    fields, and the PDF editor finds them."""
    editor = editor_with([], document=blank_form)
    for add in ADD:
        editor.frame.evaluate(add)
    with editor.answered("save") as saved:
        editor.press("ControlOrMeta+s")
    assert saved.value.json()["error"] == 0

    data = blank_form.read_bytes()
    assert apps.choose_for(blank_form) is apps.FORMS
    assert b"/AcroForm" in data
    assert sorted(re.findall(rb"/FT\s*/(\w+)", data)) == [b"Btn", b"Ch", b"Tx"]

    filling = editor_with([], document=blank_form, app=apps.PDFS)
    assert "pdfeditor" in filling.frame.url
    kinds = filling.frame.evaluate(
        "() => Asc.editor.getPDFDoc().widgets.map((w) => w.GetType())"
    )
    assert len(kinds) == 3, kinds
