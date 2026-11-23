"""A form, made, filled in and changed in the Words editor, with the tools
sdkjs-forms brings.

A form is a PDF of Euro-Office's own, carrying the .docx it was made from.
File > New > Form makes one; opened, it is filled in, as in every PDF reader;
File > Edit Form changes it. All three in the Words editor: x2t saves a form
from its .docx, so what the PDF editor filled in would be lost (web-apps
0013, notes/plans/release-0.8.md, item E).
"""

from __future__ import annotations

import io
import re
import shutil
import zipfile

import pytest

from libera import payload as payload_mod
from libera.host import apps, convert, server, session as sessions, window

# What two of the Forms tab's buttons do (FormsTab.js, onControlsSelect).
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
MARK = "Zqxfilled"


@pytest.fixture
def blank():
    """The payload's blank form, which File > New > Form starts from."""
    found = payload_mod.resolve().root / "empty" / "new.pdf"
    if not apps.is_form(found):
        pytest.skip("this payload has no blank form")
    return found


def test_a_new_form_is_made_in_the_words_editor_with_its_tools(
    editor_with, blank, tmp_path
):
    """What File > New > Form opens: a copy of the blank, untitled, in the
    session's untitled folder, which the editor changes."""
    new = tmp_path / "untitled" / "Form.pdf"
    new.parent.mkdir()
    shutil.copyfile(blank, new)

    editor = editor_with([], document=new)

    assert "documenteditor" in editor.frame.url
    assert "mode=fillforms" not in editor.frame.url
    assert editor.report()["errors"] == []
    # The Forms tab, and the API under it, come with sdkjs-forms alone.
    assert editor.frame.evaluate(FORMS), "sdkjs is built without sdkjs-forms"


def contents(form: bytes) -> bytes:
    """The document.xml of the .docx a form carries."""
    length = int(re.search(rb"/ONLYOFFICEFORM \[ 0 (\d+) \]", form).group(1))
    start = form.index(b"stream\r\n") + len(b"stream\r\n")
    with zipfile.ZipFile(io.BytesIO(form[start : start + length])) as docx:
        return docx.read("word/document.xml")


def test_a_form_opened_is_filled_in_and_keeps_what_was_filled(
    editor_with, blank, tmp_path, monkeypatch
):
    """Made with three fields and saved, then opened as a double-click opens
    it: filled in, the value typed saved in the form's document and in the
    PDF's field, which every reader reads."""
    form = tmp_path / "Form.pdf"
    shutil.copyfile(blank, form)
    with monkeypatch.context() as making:
        # As Edit Form does, so that the fields can be added.
        made = server.make_editor_url
        making.setattr(
            server,
            "make_editor_url",
            lambda *a: made(*a).replace("mode=fillforms", "mode=edit"),
        )
        editor = editor_with([], document=form)
        for add in ADD:
            editor.frame.evaluate(add)
        with editor.answered("save") as saved:
            editor.press("ControlOrMeta+s")
        assert saved.value.json()["error"] == 0
    data = form.read_bytes()
    assert apps.is_form(form)
    assert sorted(re.findall(rb"/FT\s*/(\w+)", data)) == [b"Btn", b"Ch", b"Tx"]

    filling = editor_with([], document=form)
    assert "documenteditor" in filling.frame.url
    assert "mode=fillforms" in filling.frame.url
    # As a person does: the toolbar's Next Field, which puts the cursor in
    # the first field. The page starts on the hand tool, where a click on
    # the page puts it nowhere.
    filling.frame.get_by_role("button", name=re.compile(r"Next\s*Field")).click()
    # Typed before the editor is in the field, the first key went nowhere:
    # "qxfilled" in two runs of eight.
    filling.frame.wait_for_function("() => !!Asc.editor.asc_GetCurrentContentControl()")
    filling.page.keyboard.type(MARK, delay=50)
    with filling.answered("save") as saved:
        filling.press("ControlOrMeta+s")
    assert saved.value.json()["error"] == 0

    data = form.read_bytes()
    assert apps.is_form(form)
    assert MARK.encode() in contents(data)
    utf16 = b"".join(b"\\000" + bytes([c]) for c in MARK.encode())
    assert re.search(rb"/V \(\xfe\xff" + re.escape(utf16) + rb"\)", data)


def test_edit_form_keeps_what_was_filled_in_and_not_saved(
    editor_with, blank, tmp_path, monkeypatch
):
    """Edit Form is a reload in the editing mode, so it folds the edits in as
    File > Reload does: the form then holds the value, unsaved as it was."""
    form = tmp_path / "Form.pdf"
    shutil.copyfile(blank, form)
    made = server.make_editor_url
    with monkeypatch.context() as making:
        making.setattr(
            server,
            "make_editor_url",
            lambda *a: made(*a).replace("mode=fillforms", "mode=edit"),
        )
        editor = editor_with([], document=form)
        editor.frame.evaluate(ADD[0])
        with editor.answered("save") as saved:
            editor.press("ControlOrMeta+s")
        assert saved.value.json()["error"] == 0

    filling = editor_with([], document=form)
    filling.frame.get_by_role("button", name=re.compile(r"Next\s*Field")).click()
    filling.frame.wait_for_function("() => !!Asc.editor.asc_GetCurrentContentControl()")
    filling.page.keyboard.type(MARK, delay=50)
    session = next(iter(sessions.SESSIONS.values()))
    filling.page.wait_for_timeout(3000)
    assert session.change_log, "the edits never reached the host"
    session.editing_form = True
    window.windows.fold_changes_in(session)

    assert not session.change_log
    session.out_dir.mkdir(exist_ok=True)
    out = session.out_dir / "edited.pdf"
    convert.export(session, out, 87, None)
    assert MARK.encode() in contents(out.read_bytes())
    assert MARK.encode() not in contents(form.read_bytes())
    assert "mode=edit&" in made(1, session, form.name)
