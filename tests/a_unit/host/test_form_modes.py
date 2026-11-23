"""A form is filled in when it is opened, and changed when it is being made
or when File > Edit Form says so: the editor's address says which."""

from __future__ import annotations

import json

import pytest
from support import EUROFORM_HEAD

from libera.host import apps, hooks, opening
from libera.host.server.editor import make_editor_url
from libera.host.session import SESSIONS, Session, fills_form


def session_of(tmp_path, document) -> Session:
    document.parent.mkdir(parents=True, exist_ok=True)
    document.write_bytes(EUROFORM_HEAD)
    return Session(payload=tmp_path / "payload", work=tmp_path / "w", document=document)


def test_a_form_opened_is_filled_in(tmp_path):
    opened = session_of(tmp_path, tmp_path / "Form.pdf")
    assert opened.editor is apps.FORMS
    assert fills_form(opened)
    url = make_editor_url(8765, opened, "Form.pdf")
    assert "mode=fillforms" in url
    assert "doctype=word" in url
    assert "isForm=true" in url


def test_edit_form_changes_it(tmp_path):
    opened = session_of(tmp_path, tmp_path / "Form.pdf")
    opened.editing_form = True
    assert not fills_form(opened)
    assert "mode=edit&" in make_editor_url(8765, opened, "Form.pdf")


def test_a_new_form_is_being_made(tmp_path):
    """File > New > Form: a copy of the blank, in the untitled folder."""
    made = session_of(tmp_path, tmp_path / "untitled" / "Form.pdf")
    assert made.document is not None
    assert made.document.parent == made.scratch
    assert not fills_form(made)


def test_nothing_else_is_filled_in(tmp_path):
    document = tmp_path / "Letter.docx"
    document.write_bytes(b"PK")
    letter = Session(
        payload=tmp_path / "payload", work=tmp_path / "w", document=document
    )
    assert not fills_form(letter)
    assert "mode=edit&" in make_editor_url(8765, letter, "Letter.docx")


@pytest.mark.parametrize(
    ("kind", "editor"), [(b"%PDF-1.7", apps.PDFS), (b"DOCY;v10", apps.FORMS)]
)
def test_recovered_edits_open_in_the_editor_they_were_made_in(
    tmp_path, monkeypatch, kind, editor
):
    """0.7 filled a form in in the PDF editor: its unsaved edits are a PDF's,
    which the Words editor cannot read."""
    form = tmp_path / "Form.pdf"
    crashed = tmp_path / "sessions" / "crashed"
    (crashed / "doc" / "changes").mkdir(parents=True)
    (crashed / "doc" / "changes" / "changes0.json").write_text('"x",')
    (crashed / "doc" / "Editor.bin").write_bytes(kind)
    (crashed / "current.txt").write_text(str(form))
    (crashed / "unsaved.json").write_text(json.dumps({"document": str(form)}))
    form.write_bytes(EUROFORM_HEAD)
    opened = Session(
        payload=tmp_path / "payload",
        work=tmp_path / "sessions" / "new",
        document=form,
    )
    opened.work.mkdir()
    monkeypatch.setattr(hooks, "shell", hooks.HeadlessShell())
    monkeypatch.setattr(hooks.shell, "ask_to_recover", lambda _document: True)
    monkeypatch.setattr(opening.locking, "hold", lambda *_: None)
    SESSIONS[opened.id] = opened

    assert opening.begin_opening(opened, form) is False

    assert opened.editor_bin.read_bytes() == kind
    assert opened.editor is editor
