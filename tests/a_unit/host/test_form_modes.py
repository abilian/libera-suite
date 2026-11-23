"""A form is filled in when it is opened, and changed when it is being made
or when File > Edit Form says so: the editor's address says which."""

from __future__ import annotations

from support import EUROFORM_HEAD

from libera.host import apps
from libera.host.server.editor import make_editor_url
from libera.host.session import Session, fills_form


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
