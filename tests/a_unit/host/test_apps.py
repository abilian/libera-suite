"""Which editor opens what, and what each one claims it can do."""

from __future__ import annotations

from pathlib import Path

import pytest

from libera.host import apps


@pytest.mark.parametrize(
    ("name", "expected"),
    [
        ("report.docx", "words"),
        ("report.ODT", "words"),
        ("budget.xlsx", "tables"),
        ("budget.csv", "tables"),
        ("deck.pptx", "slides"),
        ("deck.odp", "slides"),
        ("plan.vsdx", "diags"),
        ("notes", "words"),
        ("archive.tar.gz", "words"),
    ],
)
def test_the_extension_decides_which_editor_opens_it(name: str, expected: str):
    """Words is the fallback: an unknown file is a document far more often."""
    assert apps.choose_for(Path(name)).name == expected


def test_no_extension_lands_in_two_editors():
    """Two claims on one extension would make dispatch depend on list order."""
    seen: dict[str, str] = {}
    for app in apps.ALL:
        for ext in app.opens:
            assert ext not in seen, (
                f".{ext} is claimed by {seen.get(ext)} and {app.name}"
            )
            seen[ext] = app.name


@pytest.mark.parametrize("app", apps.ALL, ids=lambda a: a.name)
def test_an_editor_opens_everything_it_saves_except_pdf(app: apps.App):
    """Offering to write a format the editor cannot read back is a trap.

    PDF is the deliberate exception, the way it is in every office suite: it
    is an export, and reopening one is pdfeditor's job, which nothing here
    routes to yet.
    """
    written = {ext for _, ext in app.save_formats} - {"pdf"}
    assert written <= app.opens


@pytest.mark.parametrize("app", apps.ALL, ids=lambda a: a.name)
def test_only_an_editor_has_a_blank(app: apps.App):
    """A new document is one the editor can save. The converse does not hold:
    the PDF editor saves a PDF and makes no new one, and nothing offers it
    File > New, which goes by the blank."""
    if app.blank is not None:
        assert app.editable
    assert (app.blank is None) == (app.name in {apps.DIAGRAMS.name, apps.PDFS.name})


@pytest.mark.parametrize(
    "app", [a for a in apps.ALL if a.editable], ids=lambda a: a.name
)
def test_recent_id_is_the_id_its_own_extension_is_written_with(app):
    """Two tables naming one number: they must not drift apart."""
    assert app.recent_id == app.ids_by_ext[app.ext]


# The head of the payload's blank form, empty/new.pdf: object 1 names the
# form's metadata, then its stream, the .docx it was made from, starts.
FORM_HEAD = (
    b"%PDF-1.7\r%\xcd\xca\xd2\xa9\r1 0 obj\n<<\n/ID <06863E9BF83AAD67>\n"
    b"/Length 8296      \n/ONLYOFFICEFORM [ 0 8296 ]\n/Type /MetaOForm\n>>\n"
    b"stream\r\nPK\x03\x04"
)


@pytest.mark.parametrize(
    ("head", "expected"),
    [
        (FORM_HEAD, apps.FORMS),
        (b"%PDF-1.7\n1 0 obj\n<< /Type /Catalog >>\nendobj\n", apps.PDFS),
        # The word in a PDF's stream, as any PDF about forms may hold it.
        (
            FORM_HEAD.replace(b"/ONLYOFFICEFORM [ 0 8296 ]\n", b"") + b"ONLYOFFICEFORM",
            apps.PDFS,
        ),
    ],
)
def test_a_form_is_told_from_a_pdf_by_its_content(tmp_path, head, expected):
    document = tmp_path / "Form.pdf"
    document.write_bytes(head)
    assert apps.choose_for(document) is expected


def test_a_pdf_not_there_yet_is_the_pdf_editors(tmp_path):
    assert apps.choose_for(tmp_path / "missing.pdf") is apps.PDFS
