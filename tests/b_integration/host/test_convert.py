"""x2t, run out of the payload for real.

The unit tests can check what job file we write; only this can check that x2t
accepts it. Every conversion here starts from the Editor.bin the `opened`
fixture produced, which is the same thing a save does.
"""

from __future__ import annotations

import csv
import io
import itertools
import re
import shutil
import struct
import subprocess
import zipfile
import zlib
from typing import TYPE_CHECKING

import pytest
from support import ScriptedShell, probes, repo_root
from support.blank import with_body
from support.charts import (
    chart_docx,
    labelled_ring,
    linked_as_chart_docx,
    percent_pie,
    sample_columns,
    sunburst_docx,
    untitled_bars,
)
from support.documents import HIDDEN_TEXT, PTABS, SET_FIELD, blank_of
from support.make_sample_docx import solid_png
from support.pictures import (
    RELATIONSHIPS,
    Drawing,
    bmp,
    drawing_docx,
    image_docx,
    picture_docx,
    thin_pen_wmf,
    tiff,
    wmf_docx,
    write_pic_bullet_docx,
)
from support.protected import make_protected
from support.render import bands, colour_box, ink_rows

from libera import payload as payload_mod
from libera.host import apps, hooks, language, opening, session as sessions
from libera.host.convert import ConversionError, export
from libera.host.saving import SaveRequest, save_document
from libera.host.session import Session

if TYPE_CHECKING:
    import pathlib


def test_opening_a_document_produces_an_editor_bin(opened: Session):
    assert opened.editor_bin.stat().st_size > 0


# From each editor's blank, so an editor without one, the PDF editor's, is not
# here: tests/c_e2e/host/test_pdf.py saves a PDF.
OFFERED = [(app, ext) for app in apps.ALL if app.blank for _, ext in app.save_formats]


SENTENCE = "Libera keeps this sentence"


def _write_source(app: apps.App, tmp_path: pathlib.Path) -> pathlib.Path:
    """A document of `app`'s kind holding SENTENCE.

    Words reads it from a .txt and Tables from a .csv: x2t's Editor.bin from a
    .txt has no section properties, the shape that made Save As RTF write no
    text through payloads 0.2 to 0.4. A form is a Words document too. Slides
    has no plain-text source, so the sentence goes into the blank's title.
    """
    if app.name in {"words", "forms"}:
        source = tmp_path / "source.txt"
        source.write_text(SENTENCE + "\n", encoding="utf-8")
        return source
    if app.name == "tables":
        source = tmp_path / "source.csv"
        source.write_text(SENTENCE + "\n", encoding="utf-8")
        return source
    assert app.blank is not None
    blank = payload_mod.resolve().root / "empty" / app.blank
    source = tmp_path / f"source.{app.ext}"
    empty_title = '<a:p><a:endParaRPr lang="en-US" dirty="0"/></a:p>'
    titled = f'<a:p><a:r><a:rPr lang="en-US"/><a:t>{SENTENCE}</a:t></a:r></a:p>'
    with zipfile.ZipFile(blank) as zin, zipfile.ZipFile(source, "w") as zout:
        for item in zin.infolist():
            data = zin.read(item)
            if item.filename == "ppt/slides/slide1.xml":
                xml = data.decode("utf-8-sig")
                assert empty_title in xml, "the blank's title is not where it was"
                data = xml.replace(empty_title, titled, 1).encode()
            zout.writestr(item, data)
    return source


def _read_text(path: pathlib.Path) -> bytes:
    """Everything in `path` that can hold text, as bytes to search, with each
    run of whitespace made one space.

    A package's parts, unpacked; a
    PDF's text layer through pdftotext, which breaks a title across lines;
    RTF's text, out of its \\u escapes; anything else as it is.
    """
    if zipfile.is_zipfile(path):
        with zipfile.ZipFile(path) as z:
            data = b"\n".join(z.read(name) for name in z.namelist())
    elif path.suffix == ".pdf":
        pdftotext = shutil.which("pdftotext")
        if pdftotext is None:
            pytest.skip("no pdftotext to read the PDF's text layer")
        run = subprocess.run(
            [pdftotext, str(path), "-"], capture_output=True, check=True
        )
        data = run.stdout
    elif path.suffix == ".rtf":
        data = read_rtf_text(path).encode()
    else:
        data = path.read_bytes()
    return re.sub(rb"\s+", b" ", data)


@pytest.mark.parametrize(
    ("app", "ext"), OFFERED, ids=[f"{a.name}-{e}" for a, e in OFFERED]
)
def test_every_format_every_editor_offers_keeps_the_text(
    tmp_path: pathlib.Path, app: apps.App, ext: str
):
    """The Save As popup promises these, for each editor in turn, and each
    one has to carry the document's text, not just exist.

    x2t refuses a fair few ids sitting right beside the ones it accepts -- xls
    (258), ppt (130), odg (140), every legacy binary and flat-XML format -- so
    the only way to know which is which is to ask it. And it exits 0 having
    written a well-formed file with no body: Save As RTF did that for three
    payloads while this test checked only that the file was not empty.
    """
    session = open_in(app, _write_source(app, tmp_path), tmp_path / app.name)
    out = tmp_path / f"out.{ext}"

    export(session, out, app.ids_by_ext[ext], None)

    assert SENTENCE.encode() in _read_text(out)


def test_an_xlsb_opens_with_its_text(tmp_path: pathlib.Path):
    """Tables opens .xlsb, Excel's binary workbook, and no longer saves one:
    x2t crashed writing it on Linux (SIGSEGV), in payloads 0.4.1 and 0.5.

    Opened as x2t opens a .xlsx, it came back an empty presentation, exit 0,
    for Excel's own files too. This one was written by x2t on macOS, where
    writing it does not crash."""
    document = tmp_path / "sentence.xlsb"
    shutil.copy(repo_root() / "tests/b_integration/host/data/sentence.xlsb", document)
    table = open_in(apps.TABLES, document, tmp_path / "session")
    out = tmp_path / "out.xlsx"

    export(table, out, apps.TABLES.ids_by_ext["xlsx"], None)

    assert SENTENCE.encode() in _read_text(out)


@pytest.mark.parametrize("app", apps.ALL, ids=lambda a: a.name)
def test_no_editor_offers_a_format_its_converter_does_not_know(app: apps.App):
    assert {ext for _, ext in app.save_formats} <= set(app.ids_by_ext)


def test_plain_save_overwrites_the_document_that_is_open(opened: Session):
    """fileType 0 means "whatever it already was", and no dialog is involved."""
    before = opened.document.stat().st_mtime_ns
    result = save_document(opened, SaveRequest())

    assert result == {"error": 0, "path": str(opened.document)}
    assert opened.document.stat().st_mtime_ns != before
    # Saved means nothing left to recover.
    assert not opened.unsaved_marker.is_file()


@pytest.mark.parametrize(
    ("name", "app"),
    [
        ("SimpleMacro.docm", apps.WORDS),
        ("SimpleMacro.xlsm", apps.TABLES),
        ("SimpleMacro.pptm", apps.SLIDES),
    ],
)
def test_a_plain_save_keeps_the_documents_vba(
    name: str, app: apps.App, tmp_path: pathlib.Path
):
    """Libera runs no VBA, and a save must not take it out of the file.

    A .docm had no format id here, so a plain Save asked for a new file in a
    format with nowhere to keep the macros, and the document's own was left as
    it was."""
    document = tmp_path / name
    shutil.copy(repo_root() / "tests/b_integration/host/data" / name, document)
    vba = _read_vba(document)
    opened = open_in(app, document, tmp_path / "session")

    result = save_document(opened, SaveRequest())

    assert result == {"error": 0, "path": str(document)}
    assert _read_vba(document) == vba


def _read_vba(document: pathlib.Path) -> bytes:
    with zipfile.ZipFile(document) as package:
        (name,) = (n for n in package.namelist() if n.endswith("/vbaProject.bin"))
        return package.read(name)


def test_save_as_follows_the_extension_the_user_typed(
    opened: Session, tmp_path: pathlib.Path, monkeypatch
):
    """The chooser's suffix wins over the format the editor asked for.

    The popup and the typed name can disagree; the name is what the user sees,
    so it decides, and the format follows it.
    """
    chosen = tmp_path / "elsewhere.odt"
    named: list[pathlib.Path] = []
    monkeypatch.setattr(
        hooks,
        "shell",
        ScriptedShell(
            choose_save_path=lambda _name, _formats, _start_in: str(chosen),
            show_document=lambda _session, document: named.append(document),
        ),
    )

    result = save_document(opened, SaveRequest(file_type=65, save_as=True))

    assert result == {"error": 0, "path": str(chosen)}
    assert chosen.read_bytes()[:2] == b"PK"  # an ODF package, not a docx
    # Save As moves the session onto the new file; a plain Save now goes there,
    # and the window (and its tab) is called after it.
    assert opened.current_file.read_text() == str(chosen)
    assert named == [chosen]


def test_a_failed_save_as_leaves_the_session_on_the_open_document(
    opened: Session, tmp_path: pathlib.Path, monkeypatch
):
    """Until the new file exists, the document is still where it was.

    The session used to move first, so after a failed Save As the next plain
    Save wrote to a path the user had abandoned, and the recovery marker
    named a file that did not exist.
    """
    elsewhere = str(tmp_path / "elsewhere.odt")
    monkeypatch.setattr(
        hooks,
        "shell",
        ScriptedShell(choose_save_path=lambda _name, _formats, _start_in: elsewhere),
    )

    def fails(*_a, **_):
        msg = "x2t could not write elsewhere.odt (exit status 1)"
        raise ConversionError(msg)

    monkeypatch.setattr("libera.host.convert.export", fails)

    result = save_document(opened, SaveRequest(file_type=65, save_as=True))

    assert result["error"] == 2
    assert opened.current_file.read_text() == str(opened.document)


def test_a_cancelled_save_as_writes_nothing_and_says_nothing(
    opened: Session, monkeypatch
):
    """Error 1 is DesktopOfflineAppDocumentEndSave's "stay quiet"."""
    monkeypatch.setattr(
        hooks,
        "shell",
        ScriptedShell(choose_save_path=lambda _name, _formats, _start_in: ""),
    )
    before = opened.document.stat().st_mtime_ns

    assert save_document(opened, SaveRequest(file_type=65, save_as=True)) == {
        "error": 1
    }
    assert opened.document.stat().st_mtime_ns == before


def test_printing_makes_a_pdf_beside_the_session_not_over_the_document(
    opened: Session, monkeypatch
):
    """Print is a PDF save with no destination: it must not touch the docx."""
    monkeypatch.setattr("libera.host.desktop.open_externally", lambda _p: True)
    before = opened.document.stat().st_mtime_ns

    result = save_document(opened, SaveRequest(file_type=513, printing=True))

    assert result["error"] == 0
    assert result["path"].endswith(f"{opened.document.stem}.pdf")
    assert opened.document.stat().st_mtime_ns == before


def printing_where(monkeypatch, answer):
    """A windowed shell whose save panel answers `answer`, recording what it
    was asked; and the viewer, recording what it was handed."""
    asked: list = []
    shown: list = []

    def choose(name, formats, start_in):
        asked.append((name, formats, start_in))
        return answer

    monkeypatch.setattr(hooks, "shell", ScriptedShell(choose_save_path=choose))
    monkeypatch.setattr(
        "libera.host.desktop.open_externally", lambda path: shown.append(path) or True
    )
    return asked, shown


def test_a_print_asks_where_starting_beside_the_document(
    opened: Session, monkeypatch, tmp_path
):
    chosen = tmp_path / "elsewhere" / "Printed.pdf"
    chosen.parent.mkdir()
    asked, shown = printing_where(monkeypatch, str(chosen))

    result = save_document(opened, SaveRequest(file_type=513, printing=True))

    [(name, formats, start_in)] = asked
    assert name == f"{opened.document.stem}.pdf"
    assert start_in == opened.document.parent
    assert [ext for _, ext in formats] == ["pdf"], "a print offers PDF only"
    assert chosen.read_bytes()[:5] == b"%PDF-"
    assert shown == [chosen], "the viewer is handed the file the user kept"
    assert result["path"] == str(chosen)
    assert opened.read_current_document() == opened.document, (
        "a print is not a Save As: the window stays on its document"
    )


def test_a_cancelled_print_makes_nothing(opened: Session, monkeypatch):
    _asked, shown = printing_where(monkeypatch, "")

    assert (
        save_document(opened, SaveRequest(file_type=513, printing=True))["error"] == 1
    )
    assert shown == []


def test_a_print_is_a_pdf_whatever_name_was_typed(
    opened: Session, monkeypatch, tmp_path
):
    _asked, shown = printing_where(monkeypatch, str(tmp_path / "Printed"))

    save_document(opened, SaveRequest(file_type=513, printing=True))

    assert shown == [tmp_path / "Printed.pdf"]
    assert (tmp_path / "Printed.pdf").read_bytes()[:5] == b"%PDF-"


def test_a_print_nothing_opens_is_a_failed_print(opened: Session, monkeypatch):
    """The PDF is made, but nothing will show it: that is not a print."""
    monkeypatch.setattr("libera.host.desktop.open_externally", lambda _p: False)

    assert (
        save_document(opened, SaveRequest(file_type=513, printing=True))["error"] == 2
    )


@pytest.mark.parametrize("app", apps.ALL, ids=lambda a: a.name)
def test_the_format_table_is_what_x2t_really_does(app: apps.App):
    """The tables are documented as measured, not copied out of the header."""
    for wanted, (ext, fmt) in app.formats.items():
        if wanted == 0:
            continue
        assert wanted == fmt, f"{ext} maps to a different id than it is asked for"


def test_a_viewer_refuses_to_save(opened: Session, tmp_path: pathlib.Path):
    """Diagrams has no format x2t will write, so saving stops at the door.

    Error 1 is DesktopOfflineAppDocumentEndSave's "not saved, say nothing".
    """
    viewer = Session(
        payload=opened.payload,
        work=tmp_path / "viewer",
        document=opened.document,
        app=apps.DIAGRAMS,
    )
    sessions.configure(viewer)
    assert save_document(viewer, SaveRequest()) == {"error": 1}


def open_in(app: apps.App, document: pathlib.Path, work: pathlib.Path) -> Session:
    session = Session(
        payload=payload_mod.resolve().root, work=work, document=document, app=app
    )
    sessions.configure(session)
    opening.open_document(session, document)
    return session


CSVS = {
    "utf8-commas.csv": ("Nom,Ville\nÉlodie,Besançon\nZoë,Łódź\n", "utf-8"),
    "cp1252-semicolons.csv": ("Nom;Ville\nÉlodie;Besançon\n", "cp1252"),
    "utf8-tabs.tsv": ("Nom\tVille\nÉlodie\tBesançon\n", "utf-8"),
}


@pytest.mark.parametrize("name", CSVS)
def test_a_csv_opens_and_saves_the_way_it_was_written(tmp_path, name):
    """x2t refused every CSV (rc 88) until it was told how the text is written.

    Saved twice, because x2t's UTF-8 reader took the NULs it leaves past the
    end of the text for one more row: every save added an empty line.
    """
    text, encoding = CSVS[name]
    document = tmp_path / name
    document.write_bytes(text.encode(encoding))

    for n in range(2):
        table = open_in(apps.TABLES, document, tmp_path / f"session{n}")
        assert table.editor_bin.read_bytes()[:5] == b"XLSY;"
        assert save_document(table, SaveRequest()) == {
            "error": 0,
            "path": str(document),
        }

    # x2t starts UTF-8 with a byte-order mark; the rest is what was there.
    assert document.read_bytes().removeprefix(b"\xef\xbb\xbf") == text.encode(encoding)


def test_save_as_tsv_writes_tabs(tmp_path, monkeypatch):
    """The delimiter follows the file being written, not the one that is open."""
    text, encoding = CSVS["cp1252-semicolons.csv"]
    document = tmp_path / "a.csv"
    document.write_bytes(text.encode(encoding))
    chosen = tmp_path / "b.tsv"
    monkeypatch.setattr(
        hooks,
        "shell",
        ScriptedShell(choose_save_path=lambda _name, _formats, _start_in: str(chosen)),
    )
    table = open_in(apps.TABLES, document, tmp_path / "session")

    assert save_document(table, SaveRequest(save_as=True))["error"] == 0
    assert chosen.read_bytes().decode("cp1252") == text.replace(";", "\t")


@pytest.mark.parametrize(
    ("app", "ext"),
    [(apps.WORDS, "odt"), (apps.TABLES, "ods"), (apps.SLIDES, "odp")],
    ids=lambda v: getattr(v, "name", v),
)
def test_plain_save_writes_the_document_in_the_format_it_has(
    open_blank, tmp_path, app, ext
):
    """It used to go into the session as a .docx, and the .odt stayed as it was."""
    blank = open_blank(app)
    document = tmp_path / f"mine.{ext}"
    export(blank, document, app.ids_by_ext[ext], None)
    reopened = open_in(app, document, tmp_path / "reopened")
    before = document.stat().st_mtime_ns

    assert save_document(reopened, SaveRequest()) == {
        "error": 0,
        "path": str(document),
    }
    assert document.stat().st_mtime_ns != before


def test_closing_a_format_it_cannot_write_refuses_rather_than_asks(
    opened: Session, tmp_path
):
    """Closing saves on the GUI thread, where a save panel would wait for itself.

    x2t does not write .doc, so the save has to ask where; from there it fails
    instead, and the window stays open with the edits in it.
    """
    old = tmp_path / "Old.doc"
    old.write_bytes(b"")
    opened.current_file.write_text(str(old), encoding="utf-8")

    assert save_document(opened, SaveRequest(), may_ask=False) == {"error": 2}


def test_a_csv_with_an_emoji_saves_in_utf8(tmp_path):
    """A character outside the BMP, and x2t wrote one byte per character.

    Its converter to UTF-8 sized its buffer one unit per character, an emoji
    needs two, and the fallback wrote "é" as the single byte E9 throughout the
    file -- exiting 0. Patch 0030 fixes it; convert.export still refuses text
    that is not the UTF-8 it asked for, should it come back.
    """
    document = tmp_path / "list.csv"
    document.write_text("Nom,Description\nCleed,🎯 Échange sécurisé\n", "utf-8")
    table = open_in(apps.TABLES, document, tmp_path / "session")

    assert save_document(table, SaveRequest()) == {"error": 0, "path": str(document)}
    assert "Cleed,🎯 Échange sécurisé" in document.read_text(encoding="utf-8-sig")


def test_a_text_file_opens_past_an_emoji(tmp_path):
    """Without a byte-order mark, x2t's reader stopped at the first emoji: the
    same buffer as in the CSV writer, which patch 0030 sizes."""
    document = tmp_path / "notes.txt"
    document.write_text("avant\n🎯 cible\naprès\n", encoding="utf-8")
    notes = open_in(apps.WORDS, document, tmp_path / "session")
    docx = tmp_path / "out.docx"

    export(notes, docx, apps.WORDS.ids_by_ext["docx"], None)
    assert "après" in zipfile.ZipFile(docx).read("word/document.xml").decode()


def read_rtf_text(path: pathlib.Path) -> str:
    """The text of an RTF x2t wrote, which spells every character `\\uN*`."""
    body = path.read_text(encoding="ascii").split("\\fet2", 1)[1]
    return "".join(chr(int(n)) for n in re.findall(r"\\u(\d+)\*", body))


def write_docx_body(blank: pathlib.Path, document: pathlib.Path, body: str) -> None:
    """The blank's package, with `body` for the inside of its w:body."""
    with zipfile.ZipFile(blank) as src, zipfile.ZipFile(document, "w") as dst:
        for item in src.infolist():
            data = src.read(item)
            if item.filename == "word/document.xml":
                data = re.sub(
                    rb"<w:body>.*</w:body>",
                    f"<w:body>{body}</w:body>".encode(),
                    data,
                    flags=re.DOTALL,
                )
            dst.writestr(item, data)


PARAGRAPH = "<w:p><w:r><w:t>{}</w:t></w:r></w:p>"
BREAK = (
    '<w:p><w:pPr><w:sectPr><w:pgSz w:w="11906" w:h="16838"/></w:sectPr></w:pPr></w:p>'
)
SECTIONLESS = {
    "no section": PARAGRAPH.format("après"),
    "a break, then none": BREAK + PARAGRAPH.format("après"),
}


@pytest.mark.parametrize("body", SECTIONLESS.values(), ids=list(SECTIONLESS))
def test_save_as_rtf_keeps_the_text_after_the_last_section(open_blank, tmp_path, body):
    """x2t's RTF writer read paragraphs into sections, made from w:sectPr only.

    A body with no closing w:sectPr lost what followed the last one, all of it
    when there was none, and exited 0 over an RTF of headers. Patch 0033.
    """
    document = tmp_path / "sectionless.docx"
    blank = open_blank(apps.WORDS)
    write_docx_body(blank.document, document, body)
    opened = open_in(apps.WORDS, document, tmp_path / "session")
    rtf = tmp_path / "out.rtf"

    export(opened, rtf, apps.WORDS.ids_by_ext["rtf"], None)
    assert "après" in read_rtf_text(rtf)


def test_a_text_file_saves_as_rtf_with_its_text(tmp_path):
    """x2t's plain text reader writes a body with no w:sectPr, the case above."""
    document = tmp_path / "notes.txt"
    document.write_text("avant\naprès\n", encoding="utf-8")
    notes = open_in(apps.WORDS, document, tmp_path / "session")
    rtf = tmp_path / "out.rtf"

    export(notes, rtf, apps.WORDS.ids_by_ext["rtf"], None)
    assert "après" in read_rtf_text(rtf)


ODF_NS = (
    'xmlns:office="urn:oasis:names:tc:opendocument:xmlns:office:1.0" '
    'xmlns:style="urn:oasis:names:tc:opendocument:xmlns:style:1.0" '
    'xmlns:text="urn:oasis:names:tc:opendocument:xmlns:text:1.0" '
    'xmlns:fo="urn:oasis:names:tc:opendocument:xmlns:xsl-fo-compatible:1.0" '
    'office:version="1.2"'
)


def test_an_odt_without_master_styles_keeps_its_styles(tmp_path):
    """x2t's ODF reader skipped every style when styles.xml had no
    office:master-styles, which is optional, and a generated FAQ came out
    all in the default style. Patch 0169."""
    document = tmp_path / "faq.odt"
    with zipfile.ZipFile(document, "w") as odt:
        odt.writestr("mimetype", "application/vnd.oasis.opendocument.text")
        odt.writestr(
            "styles.xml",
            f"<office:document-styles {ODF_NS}><office:styles>"
            '<style:style style:name="Titre" style:family="paragraph">'
            '<style:text-properties fo:font-size="19pt" fo:font-weight="bold"/>'
            "</style:style></office:styles></office:document-styles>",
        )
        odt.writestr(
            "content.xml",
            f"<office:document-content {ODF_NS}><office:body><office:text>"
            '<text:p text:style-name="Titre">FAQ</text:p>'
            "</office:text></office:body></office:document-content>",
        )
    faq = open_in(apps.WORDS, document, tmp_path / "session")
    docx = tmp_path / "out.docx"

    export(faq, docx, apps.WORDS.ids_by_ext["docx"], None)
    styles = zipfile.ZipFile(docx).read("word/styles.xml").decode()
    titre = re.search(r'<w:name w:val="Titre"/>.*?</w:style>', styles)
    assert titre is not None
    assert '<w:sz w:val="38"' in titre.group()


def test_markdown_opens_and_saves(tmp_path):
    """x2t refused every .md without an encoding (rc 88)."""
    document = tmp_path / "notes.md"
    document.write_text("Un *mot* et cœur 🎯\n", encoding="utf-8")
    notes = open_in(apps.WORDS, document, tmp_path / "session")

    assert save_document(notes, SaveRequest()) == {"error": 0, "path": str(document)}
    assert "cœur 🎯" in document.read_text(encoding="utf-8")


def test_markdown_puts_no_style_of_its_own_in_the_gallery(tmp_path):
    """x2t reads Markdown as HTML, and its HTML reader names a style after
    each CSS id it compiles, text-3, text-5, and flagged every one for the
    style gallery: a document converted from Markdown offered "text-5" and
    "text-3" beside Normal (core 0198)."""
    document = tmp_path / "notes.md"
    document.write_text("# Title\n\nBody.\n\n## Part\n\nMore.\n", encoding="utf-8")
    notes = open_in(apps.WORDS, document, tmp_path / "session")
    docx = tmp_path / "notes.docx"

    export(notes, docx, apps.WORDS.ids_by_ext["docx"], None)

    styles = zipfile.ZipFile(docx).read("word/styles.xml").decode()
    gallery = [
        re.findall(r'<w:name w:val="([^"]+)"', style)[0]
        for style in re.findall(r"<w:style .*?</w:style>", styles, re.DOTALL)
        if "<w:qFormat/>" in style
    ]
    assert "Normal" in gallery
    assert not [name for name in gallery if name.startswith("text-")], gallery


MHT = (
    b"MIME-Version: 1.0\r\n"
    b'Content-Type: multipart/related; type="text/html"; boundary="b"\r\n\r\n'
    b"--b\r\nContent-Type: text/html\r\n"
    b"Content-Transfer-Encoding: quoted-printable\r\n"
    b"Content-Location: https://example.invalid/\r\n\r\n"
    b'<html><head><meta charset=3D"utf-8"></head>'
    b"<body><p>Un mot et c=C5=93ur</p></body></html>\r\n--b--\r\n"
)
FB2 = (
    '<?xml version="1.0" encoding="utf-8"?>'
    '<FictionBook xmlns="http://www.gribuser.ru/xml/fictionbook/2.0">'
    "<description><title-info><book-title>T</book-title></title-info>"
    "</description><body><section><p>Un mot et cœur</p></section></body>"
    "</FictionBook>"
).encode()


@pytest.mark.parametrize(("ext", "content"), [("mht", MHT), ("fb2", FB2)])
def test_a_format_that_needs_an_encoding_opens(tmp_path, ext, content):
    """Words listed .mht and .fb2 and never opened either: x2t refused them
    without an encoding (rc 88), as it did .md. A web page as a browser saves
    it, quoted-printable UTF-8, and a FictionBook; Words writes neither, so
    each goes out as text."""
    document = tmp_path / f"page.{ext}"
    document.write_bytes(content)
    page = open_in(apps.WORDS, document, tmp_path / "session")
    text = tmp_path / "page.txt"

    export(page, text, apps.WORDS.ids_by_ext["txt"], None)

    assert "Un mot et cœur" in text.read_text(encoding="utf-8-sig")


def test_an_epub_opens(tmp_path):
    """Words listed .epub and never opened one either (rc 88). The EPUB is
    one Words wrote, from a text file."""
    source = tmp_path / "book.txt"
    source.write_text("Un mot et cœur\n", encoding="utf-8")
    book = tmp_path / "book.epub"
    export(
        open_in(apps.WORDS, source, tmp_path / "first"),
        book,
        apps.WORDS.ids_by_ext["epub"],
        None,
    )
    text = tmp_path / "book-again.txt"

    export(
        open_in(apps.WORDS, book, tmp_path / "second"),
        text,
        apps.WORDS.ids_by_ext["txt"],
        None,
    )

    assert "Un mot et cœur" in text.read_text(encoding="utf-8-sig")


ODF_FLAT = (
    '<?xml version="1.0" encoding="UTF-8"?><office:document'
    ' xmlns:office="urn:oasis:names:tc:opendocument:xmlns:office:1.0"'
    ' xmlns:table="urn:oasis:names:tc:opendocument:xmlns:table:1.0"'
    ' xmlns:draw="urn:oasis:names:tc:opendocument:xmlns:drawing:1.0"'
    ' xmlns:svg="urn:oasis:names:tc:opendocument:xmlns:svg-compatible:1.0"'
    ' xmlns:text="urn:oasis:names:tc:opendocument:xmlns:text:1.0"'
    ' office:version="1.2" office:mimetype="application/vnd.oasis.opendocument.{kind}">'
    "<office:body>{body}</office:body></office:document>"
)
FODS = ODF_FLAT.format(
    kind="spreadsheet",
    body='<office:spreadsheet><table:table table:name="S"><table:table-row>'
    '<table:table-cell office:value-type="string"><text:p>Un mot et cœur</text:p>'
    "</table:table-cell></table:table-row></table:table></office:spreadsheet>",
)
FODP = ODF_FLAT.format(
    kind="presentation",
    body='<office:presentation><draw:page draw:name="P">'
    '<draw:frame svg:x="2cm" svg:y="2cm" svg:width="10cm" svg:height="3cm">'
    "<draw:text-box><text:p>Un mot et cœur</text:p></draw:text-box></draw:frame>"
    "</draw:page></office:presentation>",
)


# What each editor saves to, for the test to read back.
SAVED_AS = {"word": "docx", "cell": "xlsx", "slide": "pptx"}


@pytest.mark.parametrize(
    ("app", "name", "content", "expected"),
    [
        (apps.WORDS, "fdo59530.doc", None, "ccc"),
        (apps.TABLES, "sheet.fods", FODS, "Un mot et cœur"),
        (apps.SLIDES, "deck.fodp", FODP, "Un mot et cœur"),
    ],
    ids=["doc", "fods", "fodp"],
)
def test_a_listed_format_opens_as_its_editors_kind(
    tmp_path, app, name, content, expected
):
    """Words listed .doc and refused every one (rc 88); Tables and Slides
    opened a flat ODF file as a text document, which saved as nothing but
    PDF. Each now opens as its editor's own kind and saves its text."""
    document = tmp_path / name
    if content is None:
        shutil.copy(repo_root() / "tests/b_integration/host/data" / name, document)
    else:
        document.write_text(content, encoding="utf-8")
    opened = open_in(app, document, tmp_path / "session")
    saved = tmp_path / f"saved.{SAVED_AS[app.doctype]}"

    export(opened, saved, app.ids_by_ext[saved.suffix[1:]], None)

    assert expected.encode() in _read_text(saved)


# --- x2t's CSV reader skipped a character every 500,000 --------------------
#
# CSVReader drops the text it has read once it passes 500,000 characters, and
# until patch 0029 never looked at the first character after the cut: a quote,
# a delimiter or a newline there split a cell or merged two. Payload 0.3's
# host modelled the loop to name the damaged rows; 0.4's converter reads them.

# 5000 rows of 100 characters: the last newline is character 499,999.
LONG = ("x" * 99 + "\n") * 5000
CUTS = {
    "a quoted cell": LONG + 'k,"a,b",z\n',
    "an empty cell": LONG + "k,,z\n",
    "a quoted row": LONG + 'k\n"a,b",z\n',
    "a blank line": LONG + "k\n\nlast\n",
    "a letter": LONG + "k,yes,z\n",
}


def read_rows(path: pathlib.Path) -> list[list[str]]:
    """The rows, without the empty cells x2t pads a short row with on saving."""
    rows = list(csv.reader(io.StringIO(path.read_text(encoding="utf-8-sig"))))
    for row in rows:
        while row and not row[-1]:
            row.pop()
    return rows


def rows_x2t_changes(document: pathlib.Path, work: pathlib.Path) -> list[int]:
    """The first row x2t's round trip reads differently from the file, if any."""
    table = open_in(apps.TABLES, document, work)
    out = work / "out.csv"
    export(table, out, apps.TABLES.ids_by_ext["csv"], document)
    wanted, got = read_rows(document), read_rows(out)
    for number, row in enumerate(wanted, 1):
        if number > len(got) or got[number - 1] != row:
            return [number]
    return [] if len(got) == len(wanted) else [len(wanted) + 1]


@pytest.mark.parametrize("case", CUTS)
def test_x2t_reads_every_row_of_a_large_csv(tmp_path, case):
    document = tmp_path / "list.csv"
    document.write_text(CUTS[case], encoding="utf-8")

    assert rows_x2t_changes(document, tmp_path / "s") == []


def test_a_hexadecimal_value_in_a_csv_stays_text(tmp_path):
    """x2t read a cell as a number with wcstod, which reads C99 hexadecimal too:
    0x1234 came back as 4660 and an Ethereum address as 9.2233720368547758e+18,
    from an open and a save (core 0199)."""
    document = tmp_path / "addresses.csv"
    document.write_text(
        "address\n0x52908400098527886E0F7030069857D2E4169EE7\n0x1234\n-0x10\n42\n",
        encoding="utf-8",
    )

    assert rows_x2t_changes(document, tmp_path / "s") == []


BOXED = (
    '<w:p><w:r><w:t xml:space="preserve">Before </w:t></w:r><w:r><w:rPr>{}</w:rPr>'
    '<w:t>boxed</w:t></w:r><w:r><w:t xml:space="preserve"> after.</w:t></w:r></w:p>'
)
BORDER = '<w:bdr w:val="single" w:sz="8" w:space="0" w:color="000000"/>'


def open_boxed(tmp_path: pathlib.Path, rpr: str) -> Session:
    tmp_path.mkdir(exist_ok=True)
    document = tmp_path / "boxed.docx"
    write_docx_body(
        payload_mod.resolve().root / "empty" / apps.WORDS.blank,
        document,
        BOXED.format(rpr),
    )
    return open_in(apps.WORDS, document, tmp_path / "session")


def test_a_character_border_is_kept_through_a_save(tmp_path):
    """A run's border, w:bdr, had no place in the editor's binary format: a
    document read and written again lost it, in .docx and in .odt (ElixirOffice's
    #66, their fix, core 0201 and sdkjs 0008)."""
    words = open_boxed(tmp_path, BORDER)
    docx, odt = tmp_path / "out.docx", tmp_path / "out.odt"

    export(words, docx, apps.WORDS.ids_by_ext["docx"], None)
    export(words, odt, apps.WORDS.ids_by_ext["odt"], None)

    assert '<w:bdr w:val="single"' in zipfile.ZipFile(docx).read(
        "word/document.xml"
    ).decode("utf-8")
    assert 'fo:border="' in zipfile.ZipFile(odt).read("content.xml").decode("utf-8")


def dark_pixels(pdf: pathlib.Path) -> int:
    """How many pixels of the PDF's first page, drawn at 72 dpi in grey, are
    darker than mid-grey."""
    pdftoppm = shutil.which("pdftoppm")
    if pdftoppm is None:
        pytest.skip("no pdftoppm to draw the PDF's page")
    page = subprocess.run(
        [pdftoppm, "-r", "72", "-gray", "-f", "1", "-l", "1", str(pdf)],
        capture_output=True,
        check=True,
    ).stdout
    # P5, width, height, maximum value, then a byte a pixel.
    _, width, height, _ = page.split(maxsplit=4)[:4]
    return sum(1 for b in page[-int(width) * int(height) :] if b < 128)


def test_a_character_border_is_drawn(tmp_path):
    """The box around a run with w:bdr was not drawn, in the editor or in what
    it prints. The same text with and without one: the box is the difference,
    its four sides about 140 pixels at 72 dpi."""
    pdfs = []
    for name, rpr in (("plain", ""), ("boxed", BORDER)):
        words = open_boxed(tmp_path / name, rpr)
        pdfs.append(tmp_path / f"{name}.pdf")
        export(words, pdfs[-1], apps.WORDS.ids_by_ext["pdf"], None)

    plain, boxed = (dark_pixels(pdf) for pdf in pdfs)

    assert boxed - plain > 80


def word_boxes(pdf: pathlib.Path) -> str:
    """The PDF's words with their boxes, from Poppler's pdftotext -bbox. The
    pdftotext Git for Windows ships is xpdf's, which has no -bbox."""
    pdftotext = shutil.which("pdftotext")
    if pdftotext is None:
        pytest.skip("no pdftotext to measure the PDF's words")
    # xpdf's exits 99 on -v, so its status says nothing.
    version = subprocess.run(
        [pdftotext, "-v"], capture_output=True, text=True, check=False
    )
    if "Poppler" not in version.stdout + version.stderr:
        pytest.skip("pdftotext is not Poppler's, which alone has -bbox")
    return subprocess.run(
        [pdftotext, "-bbox", str(pdf), "-"], capture_output=True, text=True, check=True
    ).stdout


def test_a_font_is_found_whatever_the_case_of_its_name(tmp_path):
    """Word, like Windows, matches font names whatever their case, and the
    editor looked them up as spelt: "Open Sans SemiBold" and "Open Sans
    ExtraBold" were drawn in a substitute, Carlito here and regular Open Sans
    with more fonts installed, where the payload's faces are "Open Sans
    Semibold" and "Open Sans Extrabold" (ElixirOffice's #65, sdkjs 0006). The
    PDF names all three faces Open Sans, so this measures the word each one
    draws: a heavier face draws it wider."""
    names = ("Open Sans", "Open Sans SemiBold", "Open Sans ExtraBold")
    document = tmp_path / "weights.docx"
    write_docx_body(
        payload_mod.resolve().root / "empty" / apps.WORDS.blank,
        document,
        "".join(
            f'<w:p><w:r><w:rPr><w:rFonts w:ascii="{name}" w:hAnsi="{name}"/>'
            "</w:rPr><w:t>Hamburgefonstiv</w:t></w:r></w:p>"
            for name in names
        ),
    )
    words = open_in(apps.WORDS, document, tmp_path / "session")
    pdf = tmp_path / "weights.pdf"

    export(words, pdf, apps.WORDS.ids_by_ext["pdf"], None)

    boxes = word_boxes(pdf)
    widths = [
        float(right) - float(left)
        for left, right in re.findall(
            r'<word xMin="([\d.]+)" yMin="[\d.]+" xMax="([\d.]+)"', boxes
        )
    ]
    assert len(widths) == len(names)
    assert widths[0] < widths[1] < widths[2]


def test_an_empty_paragraph_of_size_0_still_has_a_height(tmp_path):
    """Word lays out a font size below half a point as half a point, and the
    editor took w:sz="0" at its word: an empty paragraph whose mark has it had
    no height, so a CV built on 43 of them, each the anchor of a block, had
    everything drift up the page (ElixirOffice's #73, their fix, sdkjs 0009).
    Twenty such paragraphs push the next line down; without them it starts at
    the top."""
    # No spacing before or after, as in the CV: the blank's Normal has some,
    # which would move the next line whatever the font size.
    empty = (
        '<w:p><w:pPr><w:spacing w:before="0" w:after="0"/>'
        '<w:rPr><w:sz w:val="0"/></w:rPr></w:pPr></w:p>'
    )
    after = "<w:p><w:r><w:t>After</w:t></w:r></w:p>"
    blank = payload_mod.resolve().root / "empty" / apps.WORDS.blank
    tops = []
    for name, body in (("none", after), ("twenty", empty * 20 + after)):
        document = tmp_path / f"{name}.docx"
        write_docx_body(blank, document, body)
        words = open_in(apps.WORDS, document, tmp_path / name)
        pdf = tmp_path / f"{name}.pdf"
        export(words, pdf, apps.WORDS.ids_by_ext["pdf"], None)
        tops.append(
            float(
                re.findall(r'<word xMin="[\d.]+" yMin="([\d.]+)"', word_boxes(pdf))[0]
            )
        )

    assert tops[1] - tops[0] > 5


def test_a_superscript_s_underline_is_under_the_raised_text(tmp_path):
    """Word draws a superscript's underline under the raised text, and the
    editor drew it at the line's baseline, under nothing (ElixirOffice's #67,
    their fix, sdkjs 0010). The underline's row, in the columns under "sup",
    is found on the page and must lie within the raised text's own box."""
    pdftoppm = shutil.which("pdftoppm")
    if pdftoppm is None:
        pytest.skip("no pdftoppm to draw the PDF's page")
    document = tmp_path / "sup.docx"
    write_docx_body(
        payload_mod.resolve().root / "empty" / apps.WORDS.blank,
        document,
        '<w:p><w:r><w:rPr><w:sz w:val="48"/></w:rPr><w:t xml:space="preserve">'
        'Base</w:t></w:r><w:r><w:rPr><w:u w:val="single"/>'
        '<w:vertAlign w:val="superscript"/><w:sz w:val="48"/></w:rPr>'
        "<w:t>sup</w:t></w:r></w:p>",
    )
    words = open_in(apps.WORDS, document, tmp_path / "session")
    pdf = tmp_path / "sup.pdf"
    export(words, pdf, apps.WORDS.ids_by_ext["pdf"], None)

    boxes = {
        word: tuple(float(v) for v in box)
        for *box, word in re.findall(
            r'<word xMin="([\d.]+)" yMin="([\d.]+)" xMax="([\d.]+)" yMax="([\d.]+)">'
            r"([^<]*)</word>",
            word_boxes(pdf),
        )
    }
    # At 144 dpi, two pixels a point. P5, width, height, maximum, then a byte
    # a pixel.
    page = subprocess.run(
        [pdftoppm, "-r", "144", "-gray", "-f", "1", "-l", "1", str(pdf)],
        capture_output=True,
        check=True,
    ).stdout
    width, height = (int(v) for v in page.split(maxsplit=4)[1:3])
    pixels = page[-width * height :]
    left, top, right, _ = (round(2 * v) for v in boxes["sup"])
    bottom = round(2 * boxes["Base"][3]) + 20
    underline = next(
        y
        for y in range(top, bottom)
        if sum(pixels[y * width + x] < 128 for x in range(left, right))
        > 0.8 * (right - left)
    )

    # Measured: 72.5 pt with the fix, 80.5 pt without, the box's foot at 77.5.
    assert underline < 2 * boxes["sup"][3]


ODF = (
    'xmlns:office="urn:oasis:names:tc:opendocument:xmlns:office:1.0"'
    ' xmlns:style="urn:oasis:names:tc:opendocument:xmlns:style:1.0"'
    ' xmlns:fo="urn:oasis:names:tc:opendocument:xmlns:xsl-fo-compatible:1.0"'
    ' xmlns:table="urn:oasis:names:tc:opendocument:xmlns:table:1.0"'
    ' xmlns:text="urn:oasis:names:tc:opendocument:xmlns:text:1.0"'
)


def write_ods_with_a_footer(path: pathlib.Path) -> None:
    """One sheet on a page with 2 cm margins and a header and footer 0.75 cm
    high, as LibreOffice writes one."""
    hf = '<style:header-footer-properties fo:min-height="0.75cm"/>'
    styles = (
        f'<?xml version="1.0" encoding="UTF-8"?><office:document-styles {ODF}'
        ' office:version="1.3"><office:automatic-styles>'
        '<style:page-layout style:name="pm1"><style:page-layout-properties'
        ' fo:page-width="21cm" fo:page-height="29.7cm" fo:margin-top="2cm"'
        ' fo:margin-bottom="2cm" fo:margin-left="2cm" fo:margin-right="2cm"/>'
        f"<style:header-style>{hf}</style:header-style>"
        f"<style:footer-style>{hf}</style:footer-style></style:page-layout>"
        "</office:automatic-styles><office:master-styles>"
        '<style:master-page style:name="Default" style:page-layout-name="pm1">'
        "<style:header><text:p>Head</text:p></style:header><style:footer>"
        "<text:p>Foot</text:p></style:footer></style:master-page>"
        "</office:master-styles></office:document-styles>"
    )
    content = (
        f'<?xml version="1.0" encoding="UTF-8"?><office:document-content {ODF}'
        ' office:version="1.3"><office:automatic-styles><style:style'
        ' style:name="ta1" style:family="table" style:master-page-name="Default"/>'
        "</office:automatic-styles><office:body><office:spreadsheet>"
        '<table:table table:name="Sheet1" table:style-name="ta1"><table:table-row>'
        '<table:table-cell office:value-type="string"><text:p>A</text:p>'
        "</table:table-cell></table:table-row></table:table></office:spreadsheet>"
        "</office:body></office:document-content>"
    )
    entry = '<manifest:file-entry manifest:full-path="{}" manifest:media-type="{}"/>'
    manifest = (
        '<?xml version="1.0" encoding="UTF-8"?><manifest:manifest xmlns:manifest='
        '"urn:oasis:names:tc:opendocument:xmlns:manifest:1.0" manifest:version="1.3">'
        + entry.format("/", "application/vnd.oasis.opendocument.spreadsheet")
        + entry.format("content.xml", "text/xml")
        + entry.format("styles.xml", "text/xml")
        + "</manifest:manifest>"
    )
    with zipfile.ZipFile(path, "w") as z:
        z.writestr("mimetype", "application/vnd.oasis.opendocument.spreadsheet")
        z.writestr("META-INF/manifest.xml", manifest)
        z.writestr("content.xml", content)
        z.writestr("styles.xml", styles)


def test_an_ods_keeps_its_margins_through_saves(tmp_path):
    """x2t wrote an .ods's page margins measured to the body, where ODF
    measures them to the header and footer and adds their height: each save
    added the height again, 2 cm becoming 2.75, then 4.75, then 7.5 (fixed by
    ElixirOffice, then by Euro-Office in core 55a100fd)."""
    document = tmp_path / "sheet.ods"
    write_ods_with_a_footer(document)

    for n in range(2):
        tables = open_in(apps.TABLES, document, tmp_path / f"session{n}")
        export(tables, document, apps.TABLES.ids_by_ext["ods"], document)

    layout = re.search(
        r"<style:page-layout-properties[^>]*>",
        zipfile.ZipFile(document).read("styles.xml").decode("utf-8"),
    )
    assert layout is not None
    assert 'fo:margin-top="2cm"' in layout[0]
    assert 'fo:margin-bottom="2cm"' in layout[0]


def test_a_picture_bullet_is_kept_through_a_save(tmp_path):
    """A list whose bullet is a picture lost it on a save: the editor's binary
    format had no place for w:numPicBullet, and the .docx came back with a
    text bullet (ElixirOffice's #66, their fix, core 0203 and sdkjs 0011)."""
    document = tmp_path / "bullets.docx"
    write_pic_bullet_docx(payload_mod.resolve().root, document)
    words = open_in(apps.WORDS, document, tmp_path / "session")
    saved = tmp_path / "saved.docx"

    export(words, saved, apps.WORDS.ids_by_ext["docx"], None)

    with zipfile.ZipFile(saved) as z:
        numbering = z.read("word/numbering.xml").decode("utf-8")
        rels = z.read("word/_rels/numbering.xml.rels").decode("utf-8")
        pictures = [z.read(n) for n in z.namelist() if n.startswith("word/media/")]
    assert "<w:numPicBullet " in numbering
    assert "<w:lvlPicBulletId " in numbering
    assert "/image" in rels
    assert pictures, "the bullet's picture was not kept"


def red_pixels(pdf: pathlib.Path) -> int:
    """How many pixels of the PDF's first page, drawn at 72 dpi, are red."""
    pdftoppm = shutil.which("pdftoppm")
    if pdftoppm is None:
        pytest.skip("no pdftoppm to draw the PDF's page")
    page = subprocess.run(
        [pdftoppm, "-r", "72", "-f", "1", "-l", "1", str(pdf)],
        capture_output=True,
        check=True,
    ).stdout
    # P6, width, height, maximum value, then three bytes a pixel.
    width, height = (int(v) for v in page.split(maxsplit=4)[1:3])
    pixels = page[-width * height * 3 :]
    return sum(
        1
        for i in range(0, len(pixels), 3)
        if pixels[i] > 180 and pixels[i + 1] < 60 and pixels[i + 2] < 60
    )


def test_a_picture_bullet_is_drawn(tmp_path):
    """The picture of a picture bullet was not drawn: the list showed a text
    bullet. Three items with a 12 pt red square each: about 430 red pixels at
    72 dpi."""
    document = tmp_path / "bullets.docx"
    write_pic_bullet_docx(payload_mod.resolve().root, document)
    words = open_in(apps.WORDS, document, tmp_path / "session")
    pdf = tmp_path / "bullets.pdf"

    export(words, pdf, apps.WORDS.ids_by_ext["pdf"], None)

    assert red_pixels(pdf) > 100


def test_a_missing_font_is_drawn_in_its_alternate_name(tmp_path):
    """Word draws a font that is not installed in the alternate name the
    document's font table gives it, w:altName, when that one is; the editor
    never saw the font table and drew an unknown font in Carlito (sdkjs 0012
    and core 0204, ElixirOffice's: Marianne, alternate Times New Roman)."""
    pdffonts = shutil.which("pdffonts")
    if pdffonts is None:
        pytest.skip("no pdffonts to list the PDF's fonts")
    blank = payload_mod.resolve().root / "empty" / apps.WORDS.blank
    document = tmp_path / "marianne.docx"
    body = (
        '<w:p><w:r><w:rPr><w:rFonts w:ascii="Marianne" w:hAnsi="Marianne"/></w:rPr>'
        "<w:t>Marianne, as Word draws it</w:t></w:r></w:p>"
    )
    entry = (
        '<w:font w:name="Marianne"><w:altName w:val="Liberation Serif"/>'
        '<w:family w:val="roman"/></w:font>'
    )
    with zipfile.ZipFile(blank) as src, zipfile.ZipFile(document, "w") as dst:
        for item in src.infolist():
            data = src.read(item)
            if item.filename == "word/document.xml":
                data = re.sub(
                    rb"<w:body>.*?(<w:sectPr)",
                    b"<w:body>" + body.encode() + rb"\1",
                    data,
                    flags=re.DOTALL,
                )
            elif item.filename == "word/fontTable.xml":
                data, n = re.subn(rb"(</w:fonts>)", entry.encode() + rb"\1", data)
                assert n == 1
            dst.writestr(item, data)
    words = open_in(apps.WORDS, document, tmp_path / "session")
    pdf = tmp_path / "marianne.pdf"

    export(words, pdf, apps.WORDS.ids_by_ext["pdf"], None)

    fonts = subprocess.run(
        [pdffonts, str(pdf)], capture_output=True, text=True, check=True
    ).stdout
    assert "Liberation Serif" in fonts
    assert "Carlito" not in fonts


# Office's fonts that the payload has stand-ins for, from ElixirOffice's font
# pack, each with the line height and widths of the one it stands in for.
STAND_INS = {
    "Georgia": "Gelasio Metric",
    "Century Gothic": "URW Gothic Metric",
    "Verdana": "Verdana Metric",
    "Segoe UI": "Selawik",
}


def test_officess_fonts_missing_here_are_drawn_in_their_stand_ins(tmp_path):
    """With none of Office's fonts on the machine, as on Linux, a document in
    Georgia or Century Gothic was drawn in whatever the payload had nearest,
    of other widths, and its lines broke elsewhere; a Wingdings tick needs a
    font that has it. The tests run with the machine's fonts off."""
    pdffonts = shutil.which("pdffonts")
    pdftotext = shutil.which("pdftotext")
    if pdffonts is None or pdftotext is None:
        pytest.skip("no pdffonts and pdftotext to read the PDF")
    body = "".join(
        f'<w:p><w:r><w:rPr><w:rFonts w:ascii="{font}" w:hAnsi="{font}"/></w:rPr>'
        f"<w:t>{font}</w:t></w:r></w:p>"
        for font in STAND_INS
    ) + ('<w:p><w:r><w:sym w:font="Wingdings" w:char="F0FC"/></w:r></w:p>')
    words = open_in(apps.WORDS, with_body(tmp_path, body), tmp_path / "session")
    pdf = tmp_path / "office.pdf"

    export(words, pdf, apps.WORDS.ids_by_ext["pdf"], None)

    fonts = subprocess.run(
        [pdffonts, str(pdf)], capture_output=True, text=True, check=True
    ).stdout
    for stand_in in STAND_INS.values():
        assert f"+{stand_in} " in fonts, fonts
    assert "Elixir Symbols" in fonts, fonts
    text = subprocess.run(
        [pdftotext, str(pdf), "-"], capture_output=True, text=True, check=True
    ).stdout
    assert "✔" in text or "✓" in text, text


def test_an_extended_charts_title_is_not_bold(tmp_path):
    """Word draws an extended chart's title (a sunburst, a waterfall) in the
    chart style's regular face when its runs say nothing: the PDF Word made of
    ElixirOffice's #76 embeds no bold font. The editor made every chart title
    bold, and only a classic chart's default title is (sdkjs 0013, after
    ElixirOffice 0.9.0)."""
    pdffonts = shutil.which("pdffonts")
    if pdffonts is None:
        pytest.skip("no pdffonts to list the PDF's fonts")
    document = tmp_path / "sunburst.docx"
    sunburst_docx(payload_mod.resolve().root, document, "Sales by region")
    words = open_in(apps.WORDS, document, tmp_path / "session")
    pdf = tmp_path / "sunburst.pdf"

    export(words, pdf, apps.WORDS.ids_by_ext["pdf"], None)

    fonts = subprocess.run(
        [pdffonts, str(pdf)], capture_output=True, text=True, check=True
    ).stdout.splitlines()[2:]
    assert fonts, "the title was not drawn at all"
    # A name can hold a space ("BAAAAA+Liberation Sans-Bold"): the line, not
    # its first word.
    assert not [f for f in fonts if "Bold" in f], fonts


# The Office theme's first two accents, which colour a sunburst's branches.
ACCENT1 = (0x5B, 0x9B, 0xD5)
ACCENT2 = (0xED, 0x7D, 0x31)


def test_a_sunburst_colours_its_branches_and_names_them(tmp_path):
    """Word colours each branch of a sunburst, out from the centre, in the
    next accent of the theme, and writes each segment's name in it. The editor
    drew every segment in the first accent, and no name at all (sdkjs 0024,
    after ElixirOffice 0.8.0)."""
    pdftoppm, pdftotext = shutil.which("pdftoppm"), shutil.which("pdftotext")
    if pdftoppm is None or pdftotext is None:
        pytest.skip("no Poppler to draw and read the page")
    document = tmp_path / "sunburst.docx"
    sunburst_docx(payload_mod.resolve().root, document, "Sales by region")
    words = open_in(apps.WORDS, document, tmp_path / "session")
    pdf = tmp_path / "sunburst.pdf"

    export(words, pdf, apps.WORDS.ids_by_ext["pdf"], None)

    subprocess.run(
        [
            pdftoppm,
            "-png",
            "-r",
            "30",
            "-f",
            "1",
            "-l",
            "1",
            str(pdf),
            str(tmp_path / "page"),
        ],
        check=True,
    )
    (page,) = tmp_path.glob("page*.png")
    assert colour_box(str(page), ACCENT1) is not None, "no first branch"
    assert colour_box(str(page), ACCENT2) is not None, "one colour for both branches"
    # Each name reads along the radius. pdftotext breaks turned text into
    # pieces, in no order, unless -raw, which keeps it whole, letters spaced.
    raw = subprocess.run(
        [pdftotext, "-raw", str(pdf), "-"],
        capture_output=True,
        text=True,
        check=True,
    ).stdout
    text = "".join(raw.split())
    names = ("North", "South", "Coast", "Hills", "Plain")
    assert all(name in text for name in names), text


# A positional tab to the centre of the line, then one to its right margin.


def test_a_positional_tab_moves_the_text_to_its_place(tmp_path):
    """A positional tab (`w:ptab`) goes to the centre or the edge of the area
    between the margins, whatever the tab stops. x2t wrote nothing for one, so
    the editor drew "LeftMidEnd" as one word (core 0207 and sdkjs 0017, after
    ElixirOffice 0.7.3)."""
    pdftotext = shutil.which("pdftotext")
    if pdftotext is None:
        pytest.skip("no pdftotext to read the PDF's text layer")
    document = with_body(tmp_path, PTABS)
    with zipfile.ZipFile(document) as z:
        xml = z.read("word/document.xml").decode()
    width = int(re.search(r'<w:pgSz w:w="(\d+)"', xml)[1]) / 20
    left = int(re.search(r'<w:pgMar [^>]*w:left="(\d+)"', xml)[1]) / 20
    right = width - int(re.search(r'<w:pgMar [^>]*w:right="(\d+)"', xml)[1]) / 20
    words = open_in(apps.WORDS, document, tmp_path / "session")
    pdf = tmp_path / "ptab.pdf"

    export(words, pdf, apps.WORDS.ids_by_ext["pdf"], None)

    html = subprocess.run(
        [pdftotext, "-bbox", str(pdf), "-"], capture_output=True, text=True, check=True
    ).stdout
    found = {
        word: (float(x0), float(x1))
        for x0, x1, word in re.findall(
            r'<word xMin="([\d.]+)" yMin="[\d.]+" xMax="([\d.]+)"[^>]*>([^<]+)</word>',
            html,
        )
    }
    assert {"Left", "Mid", "End"} <= found.keys(), found
    mid = sum(found["Mid"]) / 2
    assert abs(mid - (left + right) / 2) < 2, (found, left, right)
    assert abs(found["End"][1] - right) < 2, (found, right)


def test_a_set_fields_result_is_not_drawn(tmp_path):
    """A SET field sets a bookmark, and Word draws nothing for it, though the
    file holds its result. The editor drew the result (sdkjs 0018, after
    ElixirOffice 0.7.3)."""
    words = open_in(apps.WORDS, with_body(tmp_path, SET_FIELD), tmp_path / "session")
    pdf = tmp_path / "set.pdf"

    export(words, pdf, apps.WORDS.ids_by_ext["pdf"], None)

    text = _read_text(pdf).decode()
    assert "Before" in text, text
    assert "2001" not in text, text


def test_hidden_text_is_not_printed_and_takes_no_room(tmp_path):
    """Word leaves hidden text out of a page; the engine kept the mark and laid
    the text out, so a worksheet's hidden answers were printed (sdkjs 0031)."""
    words = open_in(apps.WORDS, with_body(tmp_path, HIDDEN_TEXT), tmp_path / "session")
    pdf = tmp_path / "hidden.pdf"

    export(words, pdf, apps.WORDS.ids_by_ext["pdf"], None)

    assert _read_text(pdf).decode().split() == ["Shown", "end", "ABCD", "Same", "Last"]


def _box_of(pdf: pathlib.Path, word: str) -> dict[str, float]:
    """Where the PDF's one `word` is on its page, in points."""
    pdftotext = shutil.which("pdftotext")
    if pdftotext is None:
        pytest.skip("no pdftotext to read the PDF's text layer")
    boxes = subprocess.run(
        [pdftotext, "-bbox", str(pdf), "-"], capture_output=True, text=True, check=True
    ).stdout
    # pdftotext joins or not what a no-break space separates.
    (found,) = re.findall(rf"<word ([^>]*)>[^<]*{word}<", boxes)
    return {name: float(at) for name, at in re.findall(r'(\w+)="([\d.]+)"', found)}


def _top_of(pdf: pathlib.Path, word: str) -> float:
    return _box_of(pdf, word)["yMin"]


def _end_of(pdf: pathlib.Path, word: str) -> float:
    return _box_of(pdf, word)["xMax"]


def test_space_before_is_dropped_under_a_page_frame_alone(tmp_path):
    """A letter's address frame, then its date, spaced from it: Word puts the
    date at the top of the page, and we put it below, the spacing kept, so the
    letter ran to a second page (sdkjs 0033)."""

    def date_top(name: str, first: str) -> float:
        spaced = '<w:pPr><w:spacing w:before="2608"/></w:pPr>'
        body = f"{first}<w:p>{spaced}<w:r><w:t>Zqxdate</w:t></w:r></w:p>"
        folder = tmp_path / name
        folder.mkdir()
        words = open_in(apps.WORDS, with_body(folder, body), folder / "session")
        pdf = folder / "letter.pdf"
        export(words, pdf, apps.WORDS.ids_by_ext["pdf"], None)
        return _top_of(pdf, "Zqxdate")

    frame = (
        '<w:p><w:pPr><w:framePr w:w="4820" w:h="2041" w:hRule="exact"'
        ' w:wrap="around" w:vAnchor="page" w:hAnchor="page" w:x="6237" w:y="9000"/>'
        "</w:pPr><w:r><w:t>Address</w:t></w:r></w:p>"
    )
    # Its 2608 twips are 130.4 points. The document's first paragraph keeps
    # them, in Word as here.
    kept = date_top("first", "")
    assert kept - date_top("framed", frame) == pytest.approx(130.4, abs=2)
    # Placed by the margin or the text, or in a later section, the same
    # (measured in Word, sdkjs 0041).
    section = (
        '<w:p><w:pPr><w:sectPr><w:pgSz w:w="11906" w:h="16838"/><w:pgMar w:top="1440"'
        ' w:right="1440" w:bottom="1440" w:left="1440" w:header="720" w:footer="720"'
        ' w:gutter="0"/></w:sectPr></w:pPr><w:r><w:t>First</w:t></w:r></w:p>'
    )
    tops = [date_top("framed2", frame)]
    for name, anchor in (("margin", "margin"), ("text", "text")):
        tops.append(
            date_top(name, frame.replace('vAnchor="page"', f'vAnchor="{anchor}"'))
        )
    assert max(tops) - min(tops) < 2, tops
    without = date_top("unframed", section)
    # Less the space after the paragraph before it, which the two share.
    assert without - date_top("section", section + frame) > 100
    # A drop cap is a frame too, and is part of its paragraph's text.
    cap = frame.replace("<w:framePr ", '<w:framePr w:dropCap="drop" w:lines="3" ')
    assert date_top("cap", cap) == pytest.approx(kept, abs=2)


def test_a_bordered_frames_lines_stay_together(tmp_path):
    """The rule above is for the body under a frame: a bordered frame's later
    paragraphs, after a frame's too, were each given the border's space."""
    border = 'w:val="single" w:sz="4" w:space="20" w:color="000000"'
    props = (
        '<w:pPr><w:framePr w:w="4820" w:wrap="around" w:vAnchor="page"'
        ' w:hAnchor="page" w:x="6237" w:y="3000"/>'
        f"<w:pBdr><w:top {border}/><w:bottom {border}/></w:pBdr>"
        '<w:spacing w:before="0" w:after="0" w:line="240" w:lineRule="auto"/></w:pPr>'
    )
    lines = ("Zqxa", "Zqxb", "Zqxc", "Zqxd")
    body = "".join(f"<w:p>{props}<w:r><w:t>{line}</w:t></w:r></w:p>" for line in lines)
    words = open_in(apps.WORDS, with_body(tmp_path, body), tmp_path / "session")
    pdf = tmp_path / "framed.pdf"

    export(words, pdf, apps.WORDS.ids_by_ext["pdf"], None)

    assert _top_of(pdf, "Zqxd") - _top_of(pdf, "Zqxa") < 3 * 20


def test_a_frame_in_line_stays_in_line(tmp_path):
    """What Word writes for a paragraph taken out of its style's frame. It was
    drawn at the page's top, as a footer's page number was (sdkjs 0039)."""
    frame = (
        '<w:pPr><w:framePr w:w="0" w:hRule="auto" w:wrap="auto" w:vAnchor="margin"'
        ' w:hAnchor="text" w:xAlign="left" w:yAlign="inline"/></w:pPr>'
    )
    body = (
        "<w:p><w:r><w:t>Zqxa</w:t></w:r></w:p>"
        f"<w:p>{frame}<w:r><w:t>Zqxb</w:t></w:r></w:p>"
        "<w:p><w:r><w:t>Zqxc</w:t></w:r></w:p>"
    )
    words = open_in(apps.WORDS, with_body(tmp_path, body), tmp_path / "session")
    pdf = tmp_path / "inline.pdf"

    export(words, pdf, apps.WORDS.ids_by_ext["pdf"], None)

    assert _top_of(pdf, "Zqxa") < _top_of(pdf, "Zqxb") < _top_of(pdf, "Zqxc")


def test_a_document_that_ends_with_a_table_ends_with_a_paragraph(tmp_path):
    """As in Word: after a table that fills its page, on one of its own
    (sdkjs 0040). The engine had none."""
    page = (
        '<w:sectPr><w:pgSz w:w="11906" w:h="16838"/><w:pgMar w:top="567"'
        ' w:right="567" w:bottom="567" w:left="567" w:header="284" w:footer="284"'
        ' w:gutter="0"/></w:sectPr>'
    )
    table = (
        '<w:tbl><w:tblPr><w:tblW w:w="5000" w:type="dxa"/></w:tblPr><w:tblGrid>'
        '<w:gridCol w:w="5000"/></w:tblGrid><w:tr><w:trPr><w:trHeight w:val="15600"'
        ' w:hRule="exact"/></w:trPr><w:tc><w:p><w:r><w:t>Zqxcell</w:t></w:r></w:p>'
        "</w:tc></w:tr></w:tbl>"
    )
    document = with_red_and_blue(tmp_path, table + page)
    words = open_in(apps.WORDS, document, tmp_path / "session")
    pdf = tmp_path / "table.pdf"

    export(words, pdf, apps.WORDS.ids_by_ext["pdf"], None)

    # A form feed ends each page.
    pdftotext = shutil.which("pdftotext")
    if pdftotext is None:
        pytest.skip("no pdftotext to count the pages")
    text = subprocess.run([pdftotext, str(pdf), "-"], capture_output=True, check=True)
    assert text.stdout.count(b"\f") == 2


def test_a_frames_background_reaches_its_height(tmp_path):
    """One line in a frame 3000 twips high, an address box: Word's background
    and borders go down to it, and ours stopped under the line (sdkjs 0035)."""
    pdftoppm = shutil.which("pdftoppm")
    if pdftoppm is None:
        pytest.skip("no pdftoppm to look at the page")
    body = (
        '<w:p><w:pPr><w:framePr w:w="4000" w:h="3000" w:hRule="exact"'
        ' w:wrap="around" w:vAnchor="page" w:hAnchor="page" w:x="3000" w:y="3000"/>'
        '<w:shd w:val="clear" w:color="auto" w:fill="DC0000"/></w:pPr>'
        "<w:r><w:t>Address</w:t></w:r></w:p>"
        "<w:p><w:r><w:t>Body</w:t></w:r></w:p>"
    )
    words = open_in(apps.WORDS, with_body(tmp_path, body), tmp_path / "session")
    pdf = tmp_path / "box.pdf"

    export(words, pdf, apps.WORDS.ids_by_ext["pdf"], None)

    dpi = 72
    subprocess.run(
        [
            pdftoppm,
            "-png",
            "-r",
            str(dpi),
            "-singlefile",
            str(pdf),
            str(tmp_path / "p"),
        ],
        check=True,
    )
    left, top, right, bottom = colour_box(str(tmp_path / "p.png"), RED)
    # 3000 twips are 150 points, a pixel each.
    assert (top, bottom) == pytest.approx((150, 300), abs=2)
    assert left < right


def test_a_background_leaves_out_the_space_around_its_paragraph(tmp_path):
    """A title on a band, spaced from the plain text around it: Word fills the
    band's line alone, and ours the space too (sdkjs 0036). Between two such
    paragraphs, the space is filled."""
    pdftoppm = shutil.which("pdftoppm")
    if pdftoppm is None:
        pytest.skip("no pdftoppm to look at the page")

    def band(name: str, count: int) -> int:
        title = (
            '<w:p><w:pPr><w:shd w:val="clear" w:color="auto" w:fill="DC0000"/>'
            '<w:spacing w:before="1200" w:after="1200" w:line="240"'
            ' w:lineRule="auto"/></w:pPr><w:r><w:t>Title</w:t></w:r></w:p>'
        )
        plain = "<w:p><w:r><w:t>Plain</w:t></w:r></w:p>"
        folder = tmp_path / name
        folder.mkdir()
        document = with_body(folder, plain + title * count + plain)
        words = open_in(apps.WORDS, document, folder / "session")
        pdf = folder / "band.pdf"
        export(words, pdf, apps.WORDS.ids_by_ext["pdf"], None)
        subprocess.run(
            [pdftoppm, "-png", "-r", "72", "-singlefile", str(pdf), str(folder / "p")],
            check=True,
        )
        _, top, _, bottom = colour_box(str(folder / "p.png"), RED)
        return bottom - top

    line = band("one", 1)
    assert 8 < line < 30
    # The larger of the two spaces between them, 1200 twips, 60 points.
    assert band("two", 2) == pytest.approx(2 * line + 60, abs=3)


def test_empty_paragraphs_stay_beside_a_picture_in_word_2010s_mode(tmp_path):
    """Indented to where the picture is, with room left of it: Word lays them
    out beside it up to its 2010 mode, under it since (sdkjs 0044)."""
    picture = anchored(
        "rIdBlue",
        1,
        (8000 * EMU_PER_TWIP, 2880 * EMU_PER_TWIP),
        '<wp:positionH relativeFrom="column"><wp:posOffset>900000</wp:posOffset>'
        "</wp:positionH>",
        '<wp:wrapSquare wrapText="bothSides"/>',
    )
    indent = (
        '<w:pPr><w:spacing w:before="0" w:after="0" w:line="240" w:lineRule="auto"/>'
        '<w:ind w:left="1500"/></w:pPr>'
    )
    body = (
        f"<w:p>{indent}{picture}</w:p>"
        + f"<w:p>{indent}</w:p>" * 12
        + "<w:p><w:r><w:t>Zqxafter</w:t></w:r></w:p>"
        + '<w:sectPr><w:pgSz w:w="11906" w:h="16838"/><w:pgMar w:top="1440"'
        ' w:right="1440" w:bottom="1440" w:left="1440" w:header="720" w:footer="720"'
        ' w:gutter="0"/></w:sectPr>'
    )

    def after(mode: int) -> float:
        folder = tmp_path / str(mode)
        folder.mkdir()
        document = with_red_and_blue(folder, body)
        with zipfile.ZipFile(document) as z:
            package = {n: z.read(n) for n in z.namelist()}
        settings = package["word/settings.xml"].decode()
        package["word/settings.xml"] = re.sub(
            r'(w:name="compatibilityMode"[^>]*w:val=)"\d+"', rf'\1"{mode}"', settings
        ).encode()
        with zipfile.ZipFile(document, "w") as z:
            for name, data in package.items():
                z.writestr(name, data)
        words = open_in(apps.WORDS, document, folder / "session")
        pdf = folder / "beside.pdf"
        export(words, pdf, apps.WORDS.ids_by_ext["pdf"], None)
        return _top_of(pdf, "Zqxafter")

    # The picture is 144 points high.
    assert after(15) - after(14) == pytest.approx(144, abs=15)


@pytest.mark.parametrize(
    ("sides", "kind", "start", "blank"),
    [
        (True, "nextPage", 1, True),
        (True, "nextPage", 2, False),
        (False, "nextPage", 1, False),
        (False, "oddPage", None, True),
        (False, "oddPage", 1, False),
    ],
)
def test_a_blank_page_keeps_odd_pages_on_the_front(tmp_path, sides, kind, start, blank):
    """Where Word writes one in a PDF (sdkjs 0045), and a link goes past it."""
    page = (
        '<w:pgSz w:w="11906" w:h="16838"/><w:pgMar w:top="1440" w:right="1440"'
        ' w:bottom="1440" w:left="1440" w:header="720" w:footer="720" w:gutter="0"/>'
    )
    number = "" if start is None else f'<w:pgNumType w:start="{start}"/>'
    body = (
        '<w:p><w:hyperlink w:anchor="there"><w:r><w:t>Zqxlink</w:t></w:r></w:hyperlink>'
        "</w:p>"
        f"<w:p><w:pPr><w:sectPr>{page}</w:sectPr></w:pPr><w:r><w:t>One</w:t></w:r></w:p>"
        '<w:p><w:bookmarkStart w:id="1" w:name="there"/><w:r><w:t>Two</w:t></w:r>'
        '<w:bookmarkEnd w:id="1"/></w:p>'
        f'<w:sectPr><w:type w:val="{kind}"/>{page}{number}</w:sectPr>'
    )
    document = with_red_and_blue(tmp_path, body)
    with zipfile.ZipFile(document) as z:
        package = {n: z.read(n) for n in z.namelist()}
    if sides:
        package["word/settings.xml"] = package["word/settings.xml"].replace(
            b"<w:characterSpacingControl",
            b"<w:evenAndOddHeaders/><w:characterSpacingControl",
            1,
        )
    with zipfile.ZipFile(document, "w") as z:
        for name, data in package.items():
            z.writestr(name, data)
    words = open_in(apps.WORDS, document, tmp_path / "session")
    pdf = tmp_path / "sides.pdf"

    export(words, pdf, apps.WORDS.ids_by_ext["pdf"], None)

    pdftotext, pdftohtml = shutil.which("pdftotext"), shutil.which("pdftohtml")
    if pdftotext is None or pdftohtml is None:
        pytest.skip("no poppler to read the PDF")
    text = subprocess.run([pdftotext, str(pdf), "-"], capture_output=True, check=True)
    pages = text.stdout.decode().split("\f")[:-1]
    assert [p.split() for p in pages[1:]] == ([[]] if blank else []) + [["Two"]]
    subprocess.run(
        [pdftohtml, "-q", "-xml", "-i", str(pdf), str(tmp_path / "p")], check=True
    )
    (target,) = re.findall(
        r'href="p\.(?:html|xml)#(\d+)"', (tmp_path / "p.xml").read_text()
    )
    assert int(target) == len(pages)


def test_letters_are_kerned_from_the_size_asked_for(tmp_path):
    """`w:kern`, which Word's own template has set since 2023: an A and a V are
    closer together, as in Word (sdkjs 0046). Nothing was kerned."""

    def line(name: str, size: int, kern: str) -> float:
        props = (
            '<w:rPr><w:rFonts w:ascii="Arial" w:hAnsi="Arial"/>'
            f'{kern}<w:sz w:val="{size}"/></w:rPr>'
        )
        folder = tmp_path / name
        folder.mkdir()
        body = f"<w:p><w:r>{props}<w:t>AVAVAVAVAVAVL\N{RIGHT SINGLE QUOTATION MARK}A</w:t></w:r></w:p>"
        words = open_in(apps.WORDS, with_body(folder, body), folder / "session")
        pdf = folder / "kern.pdf"
        export(words, pdf, apps.WORDS.ids_by_ext["pdf"], None)
        box = _box_of(pdf, "AVAVAVAV[^<]*")
        return box["xMax"] - box["xMin"]

    plain = line("plain", 40, "")
    assert plain - line("kerned", 40, '<w:kern w:val="28"/>') > 10
    # Smaller than the size asked for, and never.
    small = line("small", 20, "")
    assert line("below", 20, '<w:kern w:val="28"/>') == pytest.approx(small, abs=0.1)
    assert line("off", 40, '<w:kern w:val="0"/>') == pytest.approx(plain, abs=0.1)


def three_sheets(path: pathlib.Path) -> pathlib.Path:
    """A workbook of three, a word on each; the second, in front, has another
    outside its print area."""
    ns = "http://schemas.openxmlformats.org/spreadsheetml/2006/main"
    blank = payload_mod.resolve().root / "empty" / apps.TABLES.blank
    with zipfile.ZipFile(blank) as z:
        package = {n: z.read(n) for n in z.namelist()}

    def cell(ref: str, text: str) -> str:
        return f'<c r="{ref}" t="inlineStr"><is><t>{text}</t></is></c>'

    names = ("First", "Second", "Third")
    for n, name in enumerate(names, 1):
        rows = f'<row r="1">{cell("A1", f"Zqx{name}")}</row>'
        if n == 2:
            rows += f'<row r="9">{cell("A9", "Zqxoutside")}</row>'
        package[f"xl/worksheets/sheet{n}.xml"] = (
            f'<worksheet xmlns="{ns}"><sheetData>{rows}</sheetData></worksheet>'
        ).encode()
    sheets = "".join(
        f'<sheet name="{name}" sheetId="{n}" r:id="rS{n}"/>'
        for n, name in enumerate(names, 1)
    )
    package["xl/workbook.xml"] = (
        f'<workbook xmlns="{ns}" xmlns:r="{RELATIONSHIPS}"><bookViews><workbookView'
        f' activeTab="1"/></bookViews><sheets>{sheets}</sheets><definedNames>'
        '<definedName name="_xlnm.Print_Area" localSheetId="1">Second!$A$1:$B$3'
        "</definedName></definedNames></workbook>"
    ).encode()
    rels = package["xl/_rels/workbook.xml.rels"].decode()
    rels = re.sub(r'<Relationship [^>]*/worksheet"[^>]*/>', "", rels)
    links = "".join(
        f'<Relationship Id="rS{n}" Type="{RELATIONSHIPS}/worksheet"'
        f' Target="worksheets/sheet{n}.xml"/>'
        for n in (1, 2, 3)
    )
    package["xl/_rels/workbook.xml.rels"] = rels.replace(
        "</Relationships>", links + "</Relationships>"
    ).encode()
    types = package["[Content_Types].xml"].decode()
    extra = "".join(
        f'<Override PartName="/xl/worksheets/sheet{n}.xml" ContentType="application/'
        'vnd.openxmlformats-officedocument.spreadsheetml.worksheet+xml"/>'
        for n in (2, 3)
    )
    package["[Content_Types].xml"] = types.replace(
        "</Types>", extra + "</Types>"
    ).encode()
    with zipfile.ZipFile(path, "w") as z:
        for name, data in package.items():
            z.writestr(name, data)
    return path


@pytest.mark.parametrize("printing", [False, True])
def test_a_workbooks_every_sheet_is_in_its_pdf(tmp_path, printing):
    """Only the sheet in front was, and nothing said so. That one is what is
    printed, as in Excel. Either way, what is outside its print area is not."""
    workbook = three_sheets(tmp_path / "three.xlsx")
    tables = open_in(apps.TABLES, workbook, tmp_path / "session")
    pdf = tmp_path / "three.pdf"

    export(tables, pdf, apps.TABLES.ids_by_ext["pdf"], None, printing=printing)

    expected = ["ZqxSecond"] if printing else ["ZqxFirst", "ZqxSecond", "ZqxThird"]
    assert _read_text(pdf).decode().split() == expected


@pytest.mark.parametrize(("hidden", "shown"), [([2], [1, 3]), ([], [1, 2, 3])])
def test_a_hidden_slide_is_not_in_the_pdf(tmp_path, hidden, shown):
    """As in PowerPoint's: it was. (sdkjs 0056)."""
    deck = probes.slides(
        tmp_path / "deck.pptx",
        [(n, probes.Probe("transition", "")) for n in (1, 2, 3)],
    )
    with zipfile.ZipFile(deck) as z:
        parts = {n: z.read(n) for n in z.namelist()}
    slides = [n for n in parts if re.fullmatch(r"ppt/slides/slide\d+\.xml", n)]
    of = {
        n: next(s for s in slides if probes.mark(n).encode() in parts[s])
        for n in (1, 2, 3)
    }
    for n, part in of.items():
        parts[part] = parts[part].replace(b"<a:t>text", f"<a:t>Zqx{n}".encode())
    for n in hidden:
        parts[of[n]] = parts[of[n]].replace(b"<p:sld ", b'<p:sld show="0" ', 1)
    with zipfile.ZipFile(deck, "w") as z:
        for name, data in parts.items():
            z.writestr(name, data)
    slides_of = open_in(apps.SLIDES, deck, tmp_path / "session")
    pdf = tmp_path / "deck.pdf"

    export(slides_of, pdf, apps.SLIDES.ids_by_ext["pdf"], None)

    said = "".join(_read_text(pdf).decode().split())  # narrow shapes: a letter a line
    assert [n for n in (1, 2, 3) if f"Zqx{n}" in said] == shown


OASIS = "urn:oasis:names:tc:opendocument:xmlns:"
A_SHAPE = (
    '<draw:page draw:name="P" draw:master-page-name="M"><draw:custom-shape svg:x="1cm"'
    ' svg:y="1cm" svg:width="4cm" svg:height="3cm"><text:p><text:span text:style-name="S">'
    "Zqx</text:span></text:p><draw:enhanced-geometry"
    ' draw:type="rectangle" svg:viewBox="0 0 21600 21600" draw:enhanced-path="M 0 0 L'
    ' 21600 0 21600 21600 0 21600 0 0 Z N"/></draw:custom-shape></draw:page>'
)


def test_a_presentation_of_the_least_opens_every_time(tmp_path):
    """The style of its shape had none to be made from, and a family that was
    whatever the memory held: it opened now and then (core 0221)."""
    spaces = " ".join(
        f'xmlns:{p}="{OASIS}{u}:1.0"'
        for p, u in {
            **{n: n for n in ("office", "style", "text", "presentation")},
            "draw": "drawing", "fo": "xsl-fo-compatible", "svg": "svg-compatible",
        }.items()
    )  # fmt: skip
    mime = "application/vnd.oasis.opendocument.presentation"
    entries = "".join(
        f'<manifest:file-entry manifest:full-path="{n}" manifest:media-type="{m}"/>'
        for n, m in (
            ("/", mime),
            ("content.xml", "text/xml"),
            ("styles.xml", "text/xml"),
        )
    )
    deck = tmp_path / "deck.odp"
    with zipfile.ZipFile(deck, "w") as z:
        z.writestr("mimetype", mime)
        z.writestr(
            "content.xml",
            f'<office:document-content {spaces} office:version="1.3">'
            '<office:automatic-styles><style:style style:name="S" style:family="text">'
            '<style:text-properties fo:color="#336699"/></style:style>'
            f"</office:automatic-styles><office:body><office:presentation>{A_SHAPE}"
            "</office:presentation></office:body></office:document-content>",
        )
        z.writestr(
            "styles.xml",
            f'<office:document-styles {spaces} office:version="1.3"><office:styles/>'
            '<office:automatic-styles><style:page-layout style:name="L"/>'
            "</office:automatic-styles><office:master-styles><style:master-page"
            ' style:name="M" style:page-layout-name="L"/></office:master-styles>'
            "</office:document-styles>",
        )
        z.writestr(
            "META-INF/manifest.xml",
            f'<manifest:manifest xmlns:manifest="{OASIS}manifest:1.0">{entries}'
            "</manifest:manifest>",
        )
    for n in range(8):
        assert open_in(apps.SLIDES, deck, tmp_path / str(n)).document == deck


def test_a_deck_that_names_no_notes_master_is_written_as_opendocument(tmp_path):
    """It has one, as python-pptx's have: x2t crashed (core 0221)."""
    deck = tmp_path / "deck.pptx"
    blank_of(apps.SLIDES, deck)
    with zipfile.ZipFile(deck) as z:
        parts = {n: z.read(n) for n in z.namelist()}
    part = "ppt/presentation.xml"
    parts[part], found = re.subn(
        rb"<p:notesMasterIdLst>.*?</p:notesMasterIdLst>", b"", parts[part]
    )
    assert found == 1
    with zipfile.ZipFile(deck, "w") as z:
        for name, data in parts.items():
            z.writestr(name, data)
    made = tmp_path / "deck.odp"

    slides = open_in(apps.SLIDES, deck, tmp_path / "session")
    export(slides, made, apps.SLIDES.ids_by_ext["odp"], None)

    assert zipfile.is_zipfile(made)


def _middles(pdf: pathlib.Path) -> dict[str, float]:
    pdftotext = shutil.which("pdftotext")
    if pdftotext is None:
        pytest.skip("no pdftotext to read where words are")
    said = subprocess.run(
        [pdftotext, "-bbox", str(pdf), "-"], capture_output=True, text=True, check=True
    ).stdout
    return {
        m[3]: (float(m[1]) + float(m[2])) / 2
        for m in re.finditer(r'yMin="(.*?)" xMax=".*?" yMax="(.*?)">([^<]*)<', said)
    }


def test_the_lines_of_a_slide_are_where_powerpoint_has_them(tmp_path):
    """Asked of it (office-probes): the base line is at three quarters of a line
    higher than its text, and nothing is added under the last (sdkjs 0057)."""
    size, whole = 20, 24.0  # points, and 1.2 times as many: a line at 100 %
    spacings = {
        "A": ("spcPct", 100000, whole),
        "B": ("spcPct", 150000, 1.5 * whole),
        "C": ("spcPct", 200000, 2 * whole),
        "D": ("spcPct", 90000, 0.9 * whole),
        "E": ("spcPts", 4000, 40.0),
    }

    def box(n: int, name: str, anchor: str) -> str:
        kind, value, _ = spacings[name]
        lines = "".join(
            f'<a:p><a:pPr><a:lnSpc><a:{kind} val="{value}"/></a:lnSpc></a:pPr><a:r><a:rPr'
            f' lang="en-US" sz="{size}00"><a:latin typeface="Arial"/></a:rPr><a:t>'
            f"{name}{anchor}{i}</a:t></a:r></a:p>"
            for i in range(3)
        )
        return (
            f'<p:sp><p:nvSpPr><p:cNvPr id="{n + 9}" name="{name}{anchor}"/><p:cNvSpPr/><p:nvPr/>'
            f'</p:nvSpPr><p:spPr><a:xfrm><a:off x="{n * 1000000}" y="500000"/><a:ext cx="900000"'
            ' cy="4000000"/></a:xfrm><a:prstGeom prst="rect"><a:avLst/></a:prstGeom></p:spPr>'
            '<p:txBody><a:bodyPr lIns="0" tIns="0" rIns="0" bIns="0"'
            f' anchor="{anchor}"><a:noAutofit/></a:bodyPr><a:lstStyle/>{lines}</p:txBody></p:sp>'
        )

    deck = tmp_path / "deck.pptx"
    blank_of(apps.SLIDES, deck)
    with zipfile.ZipFile(deck) as z:
        parts = {n: z.read(n) for n in z.namelist()}
    slide = "ppt/slides/slide1.xml"
    boxes = [(name, anchor) for name in spacings for anchor in ("t", "b")]
    made = "".join(box(n, *of) for n, of in enumerate(boxes))
    parts[slide] = parts[slide].replace(b"</p:spTree>", made.encode() + b"</p:spTree>")
    with zipfile.ZipFile(deck, "w") as z:
        for name, data in parts.items():
            z.writestr(name, data)
    pdf = tmp_path / "deck.pdf"
    slides = open_in(apps.SLIDES, deck, tmp_path / "session")
    export(slides, pdf, apps.SLIDES.ids_by_ext["pdf"], None)

    at = _middles(pdf)
    text = 0.9726 * size  # where Arial's base line is at 100 %
    for name, (_, _, high) in spacings.items():
        for anchor in "tb":
            first, second = at[f"{name}{anchor}0"], at[f"{name}{anchor}1"]
            assert second - first == pytest.approx(high, abs=0.3), name
        base = 0.75 * high if high > whole else text - (whole - high)
        assert at[f"{name}t0"] - at["At0"] == pytest.approx(base - text, abs=0.3), name
        # On the bottom of its box, the last line is where any other's is.
        assert at[f"{name}b2"] == pytest.approx(at["Ab2"], abs=0.3), name


def _points(*values: int) -> str:
    each = "".join(
        f'<c:pt idx="{i}"><c:v>{v}</c:v></c:pt>' for i, v in enumerate(values)
    )
    return f'<c:numLit><c:ptCount val="{len(values)}"/>{each}</c:numLit>'


def _chart(tmp_path: pathlib.Path, names: list[str], lost: int, legend: str) -> str:
    """The words of a PDF of a bar chart, with where they are."""
    series = "".join(
        f'<c:ser><c:idx val="{i}"/><c:order val="{i}"/><c:tx><c:v>{name}</c:v></c:tx>'
        f"<c:val>{_points(1, 2)}</c:val></c:ser>"
        for i, name in enumerate(names)
    )
    ends = (
        '<c:scaling/><c:delete val="0"/><c:axPos val="{}"/><c:crossAx val="{}"/></c:{}>'
    )
    chart = (
        f'<c:chartSpace><c:chart><c:autoTitleDeleted val="{lost}"/><c:plotArea><c:barChart>'
        f'<c:barDir val="bar"/><c:grouping val="clustered"/>{series}<c:axId val="1"/>'
        '<c:axId val="2"/></c:barChart><c:catAx><c:axId val="1"/>'
        + ends.format("l", 2, "catAx")
        + '<c:valAx><c:axId val="2"/>'
        + ends.format("b", 1, "valAx")
        + f'</c:plotArea><c:legend>{legend}<c:overlay val="0"/></c:legend></c:chart>'
        "</c:chartSpace>"
    )
    deck = probes.slides(tmp_path / "deck.pptx", [(0, probes.Probe("chart", chart))])
    with zipfile.ZipFile(deck) as z:
        parts = {n: z.read(n) for n in z.namelist()}
    slide = "ppt/slides/slide1.xml"
    parts[slide] = parts[slide].replace(b"'900000'", b"'6000000'")
    with zipfile.ZipFile(deck, "w") as z:
        for name, data in parts.items():
            z.writestr(name, data)
    pdf = tmp_path / "deck.pdf"
    slides = open_in(apps.SLIDES, deck, tmp_path / "session")
    export(slides, pdf, apps.SLIDES.ids_by_ext["pdf"], None)
    pdftotext = shutil.which("pdftotext")
    if pdftotext is None:
        pytest.skip("no pdftotext to read where words are")
    return subprocess.run(
        [pdftotext, "-bbox", str(pdf), "-"], capture_output=True, text=True, check=True
    ).stdout


@pytest.mark.parametrize(
    ("names", "lost", "times"),
    [(["Zqxone"], 0, 2), (["Zqxone"], 1, 1), (["Zqxone", "Zqxtwo"], 0, 1)],
)
def test_a_chart_of_one_series_has_its_name_for_title(tmp_path, names, lost, times):
    """In Office, unless the title was taken off. None was shown (sdkjs 0058)."""
    said = _chart(tmp_path, names, lost, '<c:legendPos val="b"/>')
    assert said.count("Zqxone") == times


def test_a_legend_with_no_place_is_on_the_right(tmp_path):
    """It was at the bottom, over the axis (core 0222)."""
    said = _chart(tmp_path, ["Zqxone", "Zqxtwo"], 1, "<c:legendPos/>")
    left = {m[2]: float(m[1]) for m in re.finditer(r'xMin="(.*?)".*?>([^<]*)<', said)}
    others = [x for word, x in left.items() if not word.startswith("Zqx")]
    assert others
    assert left["Zqxone"] > max(others)


def test_a_legend_names_bars_from_the_top_one_down(tmp_path):
    """At the bottom too, as PowerPoint's: the last first (sdkjs 0058)."""
    said = _chart(tmp_path, ["Zqxone", "Zqxtwo"], 1, '<c:legendPos val="b"/>')
    left = {m[2]: float(m[1]) for m in re.finditer(r'xMin="(.*?)".*?>([^<]*)<', said)}
    assert left["Zqxtwo"] < left["Zqxone"]


def test_the_line_of_a_symbol_bullet_is_higher(tmp_path):
    """Asked of Word: the bullet's font counts above the line, and that is
    Microsoft's Symbol, whatever stands for it (sdkjs 0059)."""

    def level(look: str) -> probes.Probe:
        return probes.Probe(
            "level", f'<w:lvl w:ilvl="0"><w:start w:val="1"/>{look}</w:lvl>'
        )

    symbol = level(
        '<w:numFmt w:val="bullet"/><w:lvlText w:val="\uf0b7"/><w:rPr><w:rFonts'
        ' w:ascii="Symbol" w:hAnsi="Symbol" w:hint="default"/></w:rPr>'
    )
    number = level('<w:numFmt w:val="decimal"/><w:lvlText w:val="%1."/>')
    every = [symbol, symbol, number, number]
    document = probes.word(tmp_path / "list.docx", list(enumerate(every)))
    words = open_in(apps.WORDS, document, tmp_path / "session")
    pdf = tmp_path / "list.pdf"

    export(words, pdf, apps.WORDS.ids_by_ext["pdf"], None)

    at = _middles(pdf)
    first, second, third, fourth = (at[probes.mark(i)] for i in range(4))
    assert 0.3 < (second - first) - (fourth - third) < 1.5


def test_columns_of_a_section_from_right_to_left_are_too(tmp_path):
    """They went from left to right (sdkjs 0059)."""
    section = (
        '<w:pPr><w:sectPr><w:type w:val="continuous"/><w:pgSz w:w="11906" w:h="16838"/><w:pgMar'
        ' w:top="1134" w:right="1134" w:bottom="1134" w:left="1134" w:header="500"'
        ' w:footer="500" w:gutter="0"/><w:cols w:num="2" w:space="708"/>{}</w:sectPr></w:pPr>'
    )

    def left(name: str, bidi: str) -> dict[str, float]:
        body = (
            '<w:p><w:r><w:t>Zqxfirst</w:t></w:r></w:p><w:p><w:r><w:br w:type="column"/>'
            f"</w:r><w:r><w:t>Zqxsecond</w:t></w:r></w:p><w:p>{section.format(bidi)}</w:p>"
        )
        folder = tmp_path / name
        folder.mkdir()
        words = open_in(apps.WORDS, with_body(folder, body), folder / "session")
        pdf = folder / "columns.pdf"
        export(words, pdf, apps.WORDS.ids_by_ext["pdf"], None)
        return {n: _box_of(pdf, n)["xMin"] for n in ("Zqxfirst", "Zqxsecond")}

    plain, turned = left("plain", ""), left("turned", "<w:bidi/>")
    assert plain["Zqxfirst"] < plain["Zqxsecond"]
    assert turned["Zqxsecond"] < turned["Zqxfirst"]


def test_numbers_on_paper_are_the_regions(tmp_path, monkeypatch):
    """They were American, whatever the window showed."""
    monkeypatch.setattr(language, "get_format_id", lambda: 0x040C)
    workbook = tmp_path / "book.xlsx"
    blank_of(apps.TABLES, workbook)
    with zipfile.ZipFile(workbook) as z:
        parts = {n: z.read(n) for n in z.namelist()}
    ns = "http://schemas.openxmlformats.org/spreadsheetml/2006/main"
    parts["xl/worksheets/sheet1.xml"] = (
        f'<worksheet xmlns="{ns}"><sheetData><row r="1"><c r="A1"><v>7.25</v></c></row>'
        "</sheetData></worksheet>"
    ).encode()
    with zipfile.ZipFile(workbook, "w") as z:
        for name, data in parts.items():
            z.writestr(name, data)
    tables = open_in(apps.TABLES, workbook, tmp_path / "session")
    pdf = tmp_path / "book.pdf"

    export(tables, pdf, apps.TABLES.ids_by_ext["pdf"], None)

    assert _read_text(pdf).decode().split() == ["7,25"]


XDR = "http://schemas.openxmlformats.org/drawingml/2006/spreadsheetDrawing"
DRAWINGML = "http://schemas.openxmlformats.org/drawingml/2006/main"


def _red_box(pdf: pathlib.Path, page: int, out: pathlib.Path) -> tuple[int, ...]:
    """Where page `page` of `pdf` is red, in points."""
    pdftoppm = shutil.which("pdftoppm")
    if pdftoppm is None:
        pytest.skip("no pdftoppm to draw the PDF's pages")
    stem = out / f"page{page}"
    subprocess.run(
        [
            pdftoppm,
            "-png",
            "-r",
            "72",
            "-f",
            str(page),
            "-l",
            str(page),
            "-singlefile",
            str(pdf),
            str(stem),
        ],
        check=True,
    )
    box = colour_box(f"{stem}.png", (255, 0, 0))
    assert box is not None, f"nothing red on page {page}"
    return box


def _boxed_workbook(tmp_path: pathlib.Path, rows: tuple[int, int]) -> pathlib.Path:
    """A sheet numbering its rows 1 to 120 in column F, a red box anchored
    over columns A to C from row `rows[0]` to row `rows[1]`, printed."""
    workbook = tmp_path / "book.xlsx"
    blank_of(apps.TABLES, workbook)
    with zipfile.ZipFile(workbook) as z:
        parts = {n: z.read(n) for n in z.namelist()}
    ns = "http://schemas.openxmlformats.org/spreadsheetml/2006/main"
    numbers = "".join(
        f'<row r="{n}"><c r="F{n}"><v>{n}</v></c></row>' for n in range(1, 121)
    )
    parts["xl/worksheets/sheet1.xml"] = (
        f'<worksheet xmlns="{ns}" xmlns:r="{RELATIONSHIPS}"><sheetData>{numbers}'
        '</sheetData><drawing r:id="rIdBox"/></worksheet>'
    ).encode()
    parts["xl/worksheets/_rels/sheet1.xml.rels"] = (
        b'<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
        b'<Relationship Id="rIdBox" Type="http://schemas.openxmlformats.org/officeDocument/'
        b'2006/relationships/drawing" Target="../drawings/drawing1.xml"/></Relationships>'
    )
    box = (
        '<xdr:sp><xdr:nvSpPr><xdr:cNvPr id="2" name="box"/><xdr:cNvSpPr/></xdr:nvSpPr>'
        '<xdr:spPr><a:prstGeom prst="rect"><a:avLst/></a:prstGeom>'
        '<a:solidFill><a:srgbClr val="FF0000"/></a:solidFill><a:ln><a:noFill/></a:ln>'
        "</xdr:spPr></xdr:sp>"
    )
    anchor = (
        "<xdr:{0}><xdr:col>{1}</xdr:col><xdr:colOff>0</xdr:colOff>"
        "<xdr:row>{2}</xdr:row><xdr:rowOff>0</xdr:rowOff></xdr:{0}>"
    )
    parts["xl/drawings/drawing1.xml"] = (
        f'<xdr:wsDr xmlns:xdr="{XDR}" xmlns:a="{DRAWINGML}"><xdr:twoCellAnchor>'
        + anchor.format("from", 0, rows[0] - 1)
        + anchor.format("to", 3, rows[1] - 1)
        + box
        + "<xdr:clientData/></xdr:twoCellAnchor></xdr:wsDr>"
    ).encode()
    types = parts["[Content_Types].xml"].decode()
    parts["[Content_Types].xml"] = types.replace(
        "</Types>",
        '<Override PartName="/xl/drawings/drawing1.xml" ContentType="application/'
        'vnd.openxmlformats-officedocument.drawing+xml"/></Types>',
    ).encode()
    with zipfile.ZipFile(workbook, "w") as z:
        for name, data in parts.items():
            z.writestr(name, data)
    tables = open_in(apps.TABLES, workbook, tmp_path / "session")
    pdf = tmp_path / "book.pdf"
    export(tables, pdf, apps.TABLES.ids_by_ext["pdf"], None)
    return pdf


def test_a_drawing_across_a_page_break_keeps_to_its_rows(tmp_path):
    """Pictures and charts are placed on the rows as they print, which are
    not the screen's whole pixels; the second page's drawings were moved by
    the screen's rows above the page instead: a chart across the break printed
    21 points higher than Excel's on its second page. Here a red box anchored
    from row 41 to row 56, across the break after row 50, starts on its row on
    the first page and ends on its row on the second, the same way."""
    pdf = _boxed_workbook(tmp_path, (41, 56))

    pages = word_boxes(pdf).split("<page ")[1:]
    tops = [
        {
            int(w): float(y)
            for y, w in re.findall(r'yMin="([\d.]+)"[^>]*>(\d+)</word>', p)
        }
        for p in pages
    ]
    first, second = tops[0], tops[1]
    assert 41 in first, "the box does not start on the first page"
    assert 56 in second, "the box does not end on the second page"
    top_on_first = _red_box(pdf, 1, tmp_path)[1]
    bottom_on_second = _red_box(pdf, 2, tmp_path)[3]
    # To a pixel at each edge, at 72 dpi.
    assert abs((top_on_first - first[41]) - (bottom_on_second - second[56])) <= 3


def test_decimal_tabs_align_on_the_decimal_separator(tmp_path):
    """A table cell's amounts, on a decimal stop with no tab character, as Word
    aligns them, and a body's, after a tab: all on their comma (sdkjs 0034)."""
    tabs = (
        '<w:pPr><w:tabs><w:tab w:val="decimal" w:pos="1440"/></w:tabs>'
        '<w:spacing w:after="0"/></w:pPr>'
    )
    french = '<w:rPr><w:rFonts w:ascii="Arial" w:hAnsi="Arial"/><w:lang w:val="fr-FR"/></w:rPr>'

    def amount(text: str, tab: str = "") -> str:
        return f"<w:p>{tabs}<w:r>{french}{tab}<w:t>{text}</w:t></w:r></w:p>"

    # Two amounts with two decimals end together if their commas are aligned;
    # so does a third, whose thousands are grouped by a no-break space.
    cell = "".join(
        amount(text) for text in ("89,50", "245,12", "1\N{NO-BREAK SPACE}840,34")
    )
    body = (
        '<w:tbl><w:tblPr><w:tblW w:w="4000" w:type="dxa"/><w:tblLayout w:type="fixed"/>'
        '</w:tblPr><w:tblGrid><w:gridCol w:w="4000"/></w:tblGrid><w:tr><w:tc><w:tcPr>'
        f'<w:tcW w:w="4000" w:type="dxa"/></w:tcPr>{cell}</w:tc></w:tr></w:tbl>'
        + amount("77,60", "<w:tab/>")
        + amount("1234,70", "<w:tab/>")
        # A point ends a number in French, as in Word (sdkjs 0042).
        + amount("41.50", "<w:tab/>")
        # No tab, and not in a cell: not aligned.
        + amount("55,80")
    )
    words = open_in(apps.WORDS, with_body(tmp_path, body), tmp_path / "session")
    pdf = tmp_path / "amounts.pdf"

    export(words, pdf, apps.WORDS.ids_by_ext["pdf"], None)

    cells = [_end_of(pdf, text) for text in ("89,50", "245,12", "840,34")]
    assert max(cells) - min(cells) < 0.5, cells
    tabbed = [_end_of(pdf, text) for text in ("77,60", "1234,70")]
    assert max(tabbed) - min(tabbed) < 0.5, tabbed
    assert _end_of(pdf, "41.50") == pytest.approx(tabbed[0], abs=0.5)
    # 72 points from the margin, then the comma and the decimals.
    assert tabbed[0] - _end_of(pdf, "55,80") > 40


EMU_PER_TWIP = 635
RED, BLUE = (220, 0, 0), (0, 0, 220)


def anchored(rid: str, n: int, size: tuple[int, int], h: str, wrap: str) -> str:
    """A floating picture, `h` its horizontal position, the top of the
    paragraph its vertical one."""
    cx, cy = size
    return (
        '<w:r><w:drawing><wp:anchor distT="0" distB="0" distL="0" distR="0"'
        f' simplePos="0" relativeHeight="{n}" behindDoc="0" locked="0"'
        ' layoutInCell="1" allowOverlap="1"><wp:simplePos x="0" y="0"/>'
        f"{h}"
        '<wp:positionV relativeFrom="paragraph"><wp:posOffset>0</wp:posOffset>'
        f'</wp:positionV><wp:extent cx="{cx}" cy="{cy}"/>{wrap}'
        f'<wp:docPr id="{n}" name="p{n}"/>'
        '<a:graphic xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main">'
        '<a:graphicData uri="http://schemas.openxmlformats.org/drawingml/2006/picture">'
        '<pic:pic xmlns:pic="http://schemas.openxmlformats.org/drawingml/2006/picture">'
        f'<pic:nvPicPr><pic:cNvPr id="{n}" name="p{n}"/><pic:cNvPicPr/></pic:nvPicPr>'
        f'<pic:blipFill><a:blip xmlns:r="{RELATIONSHIPS}" r:embed="{rid}"/>'
        "<a:stretch><a:fillRect/></a:stretch></pic:blipFill>"
        f'<pic:spPr><a:xfrm><a:off x="0" y="0"/><a:ext cx="{cx}" cy="{cy}"/>'
        '</a:xfrm><a:prstGeom prst="rect"/></pic:spPr></pic:pic></a:graphicData>'
        "</a:graphic></wp:anchor></w:drawing></w:r>"
    )


def with_red_and_blue(tmp_path: pathlib.Path, body: str) -> pathlib.Path:
    """A document of that body, its last section's properties included, with a
    red picture, rIdRed, and a blue one, rIdBlue."""
    document = with_body(tmp_path, "")
    with zipfile.ZipFile(document) as z:
        package = {n: z.read(n) for n in z.namelist()}
    xml = package["word/document.xml"].decode()
    package["word/document.xml"] = re.sub(
        r"<w:body>.*</w:body>",
        lambda _: f"<w:body>{body}</w:body>",
        xml,
        flags=re.DOTALL,
    ).encode()
    package["word/_rels/document.xml.rels"] = (
        package["word/_rels/document.xml.rels"]
        .decode()
        .replace(
            "</Relationships>",
            f'<Relationship Id="rIdRed" Type="{RELATIONSHIPS}/image"'
            ' Target="media/red.png"/>'
            f'<Relationship Id="rIdBlue" Type="{RELATIONSHIPS}/image"'
            ' Target="media/blue.png"/></Relationships>',
        )
        .encode()
    )
    types = package["[Content_Types].xml"].decode()
    if 'Extension="png"' not in types:
        types = types.replace(
            "</Types>", '<Default Extension="png" ContentType="image/png"/></Types>'
        )
    package["[Content_Types].xml"] = types.encode()
    package["word/media/red.png"] = solid_png(8, 8, RED)
    package["word/media/blue.png"] = solid_png(8, 8, BLUE)
    with zipfile.ZipFile(document, "w") as z:
        for name, data in package.items():
            z.writestr(name, data)
    return document


def test_a_picture_follows_its_paragraph_into_the_next_column(tmp_path):
    """A picture placed against its paragraph's column goes in the column the
    paragraph's text is in. A picture filling the first column pushes the
    text into the second, and the editor placed the second picture against
    the empty piece the paragraph left in the first, under the one that
    fills it (ElixirOffice's #57, sdkjs 0020, after their 0.9.0)."""
    pdftoppm = shutil.which("pdftoppm")
    if pdftoppm is None:
        pytest.skip("no pdftoppm to draw the PDF")
    column = (12240 - 2 * 1440 - 720) // 2  # two columns, 720 between
    filler = anchored(
        "rIdRed",
        1,
        (column * EMU_PER_TWIP, 12960 * EMU_PER_TWIP),
        '<wp:positionH relativeFrom="margin"><wp:posOffset>0</wp:posOffset>'
        "</wp:positionH>",
        '<wp:wrapSquare wrapText="bothSides"/>',
    )
    follower = anchored(
        "rIdBlue",
        2,
        (1440 * EMU_PER_TWIP, 1440 * EMU_PER_TWIP),
        '<wp:positionH relativeFrom="column"><wp:posOffset>0</wp:posOffset>'
        "</wp:positionH>",
        "<wp:wrapNone/>",
    )
    body = (
        f"<w:p>{filler}</w:p>"
        f"<w:p>{follower}<w:r><w:t>Come and worship</w:t></w:r></w:p>"
        '<w:sectPr><w:pgSz w:w="12240" w:h="15840"/>'
        '<w:pgMar w:top="1440" w:right="1440" w:bottom="1440" w:left="1440"'
        ' w:header="720" w:footer="720" w:gutter="0"/>'
        '<w:cols w:num="2" w:space="720"/></w:sectPr>'
    )
    document = with_red_and_blue(tmp_path, body)
    words = open_in(apps.WORDS, document, tmp_path / "session")
    pdf = tmp_path / "columns.pdf"

    export(words, pdf, apps.WORDS.ids_by_ext["pdf"], None)

    subprocess.run(
        [
            pdftoppm,
            "-png",
            "-r",
            "20",
            "-f",
            "1",
            "-l",
            "1",
            str(pdf),
            str(tmp_path / "page"),
        ],
        check=True,
    )
    (page,) = tmp_path.glob("page*.png")
    red = colour_box(str(page), RED)
    blue = colour_box(str(page), BLUE)
    assert red is not None, "the picture that fills the first column is missing"
    assert blue is not None, "the second picture is hidden"
    # In the second column, at its top, where the paragraph's text is.
    assert blue[0] > red[2], (red, blue)
    assert blue[1] == red[1], (red, blue)


def test_a_picture_follows_its_paragraph_when_columns_are_balanced(tmp_path):
    """A section's columns are balanced when another follows on the page. Its
    pictures were placed before, all the text in a first column as high as the
    page, and stayed there (sdkjs 0038)."""
    pdftoppm = shutil.which("pdftoppm")
    if pdftoppm is None:
        pytest.skip("no pdftoppm to draw the PDF")
    picture = anchored(
        "rIdBlue",
        1,
        (720 * EMU_PER_TWIP, 720 * EMU_PER_TWIP),
        '<wp:positionH relativeFrom="column"><wp:posOffset>0</wp:posOffset>'
        "</wp:positionH>",
        '<wp:wrapSquare wrapText="bothSides"/>',
    )
    page = (
        '<w:pgSz w:w="12240" w:h="15840"/>'
        '<w:pgMar w:top="1440" w:right="1440" w:bottom="1440" w:left="1440"'
        ' w:header="720" w:footer="720" w:gutter="0"/>'
    )
    spacing = '<w:spacing w:before="0" w:after="0" w:line="240" w:lineRule="auto"/>'
    body = (
        "".join(
            f"<w:p><w:pPr>{spacing}</w:pPr>{picture if n == 15 else ''}"
            f"<w:r><w:t>Zqx{n:02}</w:t></w:r></w:p>"
            for n in range(20)
        )
        + f'<w:p><w:pPr>{spacing}<w:sectPr>{page}<w:cols w:num="2" w:space="720"/>'
        "</w:sectPr></w:pPr></w:p>"
        f'<w:p><w:r><w:t>After</w:t></w:r></w:p><w:sectPr><w:type w:val="continuous"/>{page}'
        '<w:cols w:space="720"/></w:sectPr>'
    )
    document = with_red_and_blue(tmp_path, body)
    words = open_in(apps.WORDS, document, tmp_path / "session")
    pdf = tmp_path / "balanced.pdf"

    export(words, pdf, apps.WORDS.ids_by_ext["pdf"], None)

    subprocess.run(
        [pdftoppm, "-png", "-r", "72", "-singlefile", str(pdf), str(tmp_path / "p")],
        check=True,
    )
    left, top, _, _ = colour_box(str(tmp_path / "p.png"), BLUE)
    # In the second column, beside its paragraph's word.
    assert left == pytest.approx(324, abs=2)
    assert top == pytest.approx(_top_of(pdf, "Zqx15"), abs=8)


def balanced(
    tmp_path: pathlib.Path, paragraphs: str, last: str = "Zqxlast"
) -> pathlib.Path:
    """The PDF of those, in two columns balanced on the page, `last` the last."""
    page = (
        '<w:pgSz w:w="11906" w:h="16838"/><w:pgMar w:top="1440" w:right="1440"'
        ' w:bottom="1440" w:left="1440" w:header="720" w:footer="720" w:gutter="0"/>'
    )
    body = (
        f'{paragraphs}<w:p><w:pPr><w:sectPr>{page}<w:cols w:num="2" w:space="720"/>'
        f"</w:sectPr></w:pPr><w:r><w:t>{last}</w:t></w:r></w:p>"
        '<w:p><w:r><w:t>After</w:t></w:r></w:p><w:sectPr><w:type w:val="continuous"/>'
        f"{page}</w:sectPr>"
    )
    document = with_red_and_blue(tmp_path, body)
    words = open_in(apps.WORDS, document, tmp_path / "session")
    pdf = tmp_path / "balanced.pdf"
    export(words, pdf, apps.WORDS.ids_by_ext["pdf"], None)
    return pdf


SINGLE = '<w:spacing w:before="0" w:after="0" w:line="240" w:lineRule="auto"/>'
MIDDLE = 298  # of the page, in points


def test_the_last_of_balanced_columns_is_not_the_longest(tmp_path):
    """Seven spaced lines and a last paragraph of two: Word puts five in the
    first column rather than leave the last a line longer (sdkjs 0047)."""
    spaced = SINGLE.replace('w:after="0"', 'w:after="80"')
    lines = "".join(
        f"<w:p><w:pPr>{spaced}</w:pPr><w:r><w:t>Zqx{n}</w:t></w:r></w:p>"
        for n in range(7)
    )
    pdf = balanced(tmp_path, lines, last="Zqxlast</w:t><w:br/><w:t>Zqxend")
    left = [n for n in range(7) if _box_of(pdf, f"Zqx{n}")["xMin"] < MIDDLE]
    assert left == [0, 1, 2, 3, 4]


def test_a_heading_stays_with_its_text_in_balanced_columns(tmp_path):
    """Nine lines again, the fifth kept with the sixth: both in the same
    column, as in Word (sdkjs 0047)."""
    lines = "".join(
        f"<w:p><w:pPr>{'<w:keepNext/>' if n == 4 else ''}{SINGLE}</w:pPr>"
        f"<w:r><w:t>Zqx{n}</w:t></w:r></w:p>"
        for n in range(8)
    )
    pdf = balanced(tmp_path, lines)
    heading, text = (_box_of(pdf, f"Zqx{n}")["xMin"] > MIDDLE for n in (4, 5))
    assert heading == text


def test_an_extended_chart_linked_as_a_chart_is_drawn(tmp_path):
    """Apache POI links an extended chart's part as a classic chart, with a
    picture to fall back on. Word draws the chart; x2t read the part as a
    classic chart, found none, and drew neither it nor the picture
    (ElixirOffice's #76, core 0209, after their 0.7.3 and 0.8.0)."""
    document = tmp_path / "linked.docx"
    linked_as_chart_docx(payload_mod.resolve().root, document, "Sales by region")
    words = open_in(apps.WORDS, document, tmp_path / "session")
    pdf = tmp_path / "linked.pdf"

    export(words, pdf, apps.WORDS.ids_by_ext["pdf"], None)

    assert "Sales by region" in _read_text(pdf).decode()


DAYS = ("Sun", "Mon", "Tue", "Wed", "Thu", "Fri", "Sat")


def test_an_autofit_column_has_room_for_the_first_line_indent(tmp_path):
    """Word sizes an autofit table's columns so that a word fits beside its
    paragraph's first-line indent, in a document of every compatibility mode;
    the editor counted the indent from Word 2013's mode only. A Word 2007
    calendar whose cells inherit an indent from Normal came out with "Su" over
    "n" and "2" over "3" (ElixirOffice's #66, their fix, sdkjs 0007)."""

    def row(words) -> str:
        return (
            "<w:tr>"
            + "".join(
                '<w:tc><w:tcPr><w:tcW w:w="0" w:type="auto"/></w:tcPr>'
                '<w:p><w:pPr><w:ind w:firstLine="432"/></w:pPr>'
                f"<w:r><w:t>{word}</w:t></w:r></w:p></w:tc>"
                for word in words
            )
            + "</w:tr>"
        )

    numbers = [str(n) for n in range(23, 30)]
    table = (
        '<w:tbl><w:tblPr><w:tblW w:w="0" w:type="auto"/></w:tblPr><w:tblGrid>'
        + '<w:gridCol w:w="600"/>' * 7
        + "</w:tblGrid>"
        + row(DAYS)
        + row(numbers)
        + "</w:tbl><w:p/>"
    )
    document = tmp_path / "calendar.docx"
    blank = payload_mod.resolve().root / "empty" / apps.WORDS.blank
    with zipfile.ZipFile(blank) as src, zipfile.ZipFile(document, "w") as dst:
        for item in src.infolist():
            data = src.read(item)
            if item.filename == "word/document.xml":
                data = re.sub(
                    rb"<w:body>.*?(<w:sectPr)",
                    b"<w:body>" + table.encode() + rb"\1",
                    data,
                    flags=re.DOTALL,
                )
            elif item.filename == "word/settings.xml":
                data, n = re.subn(
                    rb'(w:name="compatibilityMode"[^>]*w:val=")15"', rb'\g<1>12"', data
                )
                assert n == 1
            dst.writestr(item, data)
    words = open_in(apps.WORDS, document, tmp_path / "session")
    pdf = tmp_path / "calendar.pdf"

    export(words, pdf, apps.WORDS.ids_by_ext["pdf"], None)

    text = word_boxes(pdf)
    drawn = re.findall(r"<word [^>]*>([^<]*)</word>", text)
    assert drawn == [*DAYS, *numbers]


def test_a_metafile_s_thin_lines_are_drawn_a_pixel_wide(live_payload, tmp_path):
    """The editor draws a WMF or EMF from the SVG x2t writes of it on opening,
    and x2t scaled a pen one logical unit wide with the drawing: a CAD drawing's
    lines came out a fiftieth of a pixel wide and the picture looked empty
    (ElixirOffice's #61). GDI draws no line thinner than a pixel, and core 0200
    does the same."""
    document = tmp_path / "drawing.docx"
    wmf_docx(live_payload, document, thin_pen_wmf())

    words = open_in(apps.WORDS, document, tmp_path / "session")

    [svg] = words.media.glob("*.svg")
    lines = re.findall(r"<(?:polyline|line|path)\b[^>]*>", svg.read_text())
    assert len(lines) == 2
    assert all('vector-effect="non-scaling-stroke"' in line for line in lines)


HANDOUT = "http://schemas.openxmlformats.org/presentationml/2006/main"


def test_a_save_keeps_a_handout_master_the_engine_does_not_read(tmp_path):
    """Through a plain save of the open file, which is where it is carried from."""
    slides = apps.SLIDES
    document = tmp_path / "handout.pptx"
    with zipfile.ZipFile(payload_mod.resolve().root / "empty" / slides.blank) as z:
        parts = {n: z.read(n) for n in z.namelist() if not n.endswith("/")}
    parts["ppt/handoutMasters/handoutMaster1.xml"] = (
        f'<p:handoutMaster xmlns:p="{HANDOUT}"><p:cSld name="Ours"/></p:handoutMaster>'
    ).encode()
    for name, end, text in (
        (
            "[Content_Types].xml",
            b"</Types>",
            (
                '<Override PartName="/ppt/handoutMasters/handoutMaster1.xml" ContentType='
                '"application/vnd.openxmlformats-officedocument.presentationml.handoutMaster+xml"/>'
            ),
        ),
        (
            "ppt/_rels/presentation.xml.rels",
            b"</Relationships>",
            (
                f'<Relationship Id="rIdH" Type="{RELATIONSHIPS}/handoutMaster"'
                ' Target="handoutMasters/handoutMaster1.xml"/>'
            ),
        ),
        (
            "ppt/presentation.xml",
            b"<p:sldIdLst",
            (
                f'<p:handoutMasterIdLst><p:handoutMasterId xmlns:r="{RELATIONSHIPS}"'
                ' r:id="rIdH"/></p:handoutMasterIdLst>'
            ),
        ),
    ):
        assert parts[name].count(end) == 1
        parts[name] = parts[name].replace(
            end,
            text.encode() + end,
        )
    with zipfile.ZipFile(document, "w") as z:
        for name, data in parts.items():
            z.writestr(name, data)
    session = open_in(slides, document, tmp_path / "session")
    write_empty_log(session)

    assert save_document(session, SaveRequest())["error"] == 0

    with zipfile.ZipFile(document) as z:
        assert b'name="Ours"' in z.read("ppt/handoutMasters/handoutMaster1.xml")
        assert b"handoutMasterId " in z.read("ppt/presentation.xml")


# Each lost a unit at a save, the rotation one at every save; the sizes were
# rounded to half a point (sdkjs 0050).
PRECISE = {
    "rot": "14380361",
    "x": "2505075",
    "cx": "3105337",
    "sz": "675",
    "spcPct": "115000",
}


def test_a_save_keeps_a_shapes_numbers_as_they_are(tmp_path):
    slides = apps.SLIDES
    document = tmp_path / "shape.pptx"
    with zipfile.ZipFile(payload_mod.resolve().root / "empty" / slides.blank) as z:
        parts = {n: z.read(n) for n in z.namelist() if not n.endswith("/")}
    shape = (
        '<p:sp><p:nvSpPr><p:cNvPr id="77" name="Precise"/><p:cNvSpPr/><p:nvPr/></p:nvSpPr>'
        '<p:spPr><a:xfrm rot="{rot}"><a:off x="{x}" y="914400"/><a:ext cx="{cx}"'
        ' cy="914400"/></a:xfrm><a:prstGeom prst="rect"><a:avLst/></a:prstGeom></p:spPr>'
        '<p:txBody><a:bodyPr/><a:lstStyle/><a:p><a:pPr><a:lnSpc><a:spcPct val="{spcPct}"/>'
        '</a:lnSpc></a:pPr><a:r><a:rPr lang="en-US" sz="{sz}"/><a:t>small</a:t></a:r></a:p>'
        "</p:txBody></p:sp>"
    ).format(**PRECISE)
    part = "ppt/slides/slide1.xml"
    assert parts[part].count(b"</p:spTree>") == 1
    parts[part] = parts[part].replace(b"</p:spTree>", shape.encode() + b"</p:spTree>")
    with zipfile.ZipFile(document, "w") as z:
        for name, data in parts.items():
            z.writestr(name, data)

    for n in (1, 2):
        session = open_in(slides, document, tmp_path / f"session{n}")
        document = tmp_path / f"saved{n}.pptx"
        save_through_the_engine(session, document)

    with zipfile.ZipFile(document) as z:
        saved = z.read(part).decode()
    saved = saved[saved.index('name="Precise"') :]
    found = {
        name: re.findall(rf'[ :]{name}(?: val)?="(\d+)"', saved)[0] for name in PRECISE
    }
    assert found == PRECISE


# Wider than the 2000 pixels pictures were cut down to, and noisy, so that a
# jpeg of it is not the same picture.
NOISE = bytes((x * 97 + x * x * 31) % 256 for x in range(2400 * 3))
KEPT_PICTURES = {
    "8bit.tif": tiff(2400, 16, NOISE),
    "16bit.tif": tiff(2400, 16, NOISE * 2),
    "picture.bmp": bmp(2400, 16, NOISE),
}


def write_empty_log(session: Session) -> None:
    """Without one, a save is x2t's alone and the engine has no part in it."""
    log = session.doc / "changes" / "changes0.json"
    log.parent.mkdir(exist_ok=True)
    log.write_text("[]")


def save_through_the_engine(session: Session, out: pathlib.Path) -> None:
    """As an edited document is saved, with no edit in it."""
    write_empty_log(session)
    ext = out.suffix.removeprefix(".")
    export(session, out, session.editor.ids_by_ext[ext], None)


@pytest.mark.parametrize("name", KEPT_PICTURES)
def test_a_save_keeps_the_file_of_a_picture_drawn_from_a_conversion(
    live_payload, tmp_path, name
):
    """A TIFF came back as a jpeg, at most 2000 pixels wide (core 0213)."""
    document = tmp_path / "picture.docx"
    image_docx(live_payload, document, name, KEPT_PICTURES[name])
    words = open_in(apps.WORDS, document, tmp_path / "session")

    save_through_the_engine(words, tmp_path / "out.docx")

    with zipfile.ZipFile(tmp_path / "out.docx") as z:
        [picture] = [n for n in z.namelist() if n.startswith("word/media/")]
        assert z.read(picture) == KEPT_PICTURES[name]
        kind = "bmp" if name.endswith("bmp") else "tiff"
        assert f'ContentType="image/{kind}"' in z.read("[Content_Types].xml").decode()
        assert (
            picture.removeprefix("word/")
            in z.read("word/_rels/document.xml.rels").decode()
        )


CHART = "http://schemas.openxmlformats.org/drawingml/2006/chart"


def test_a_save_keeps_a_charts_workbook(live_payload, tmp_path):
    """It was written again from the data the editor holds: what the engine does
    not read of it was lost (core 0215)."""
    workbook = tmp_path / "book.xlsx"
    shutil.copyfile(live_payload / "empty" / apps.TABLES.blank, workbook)
    with zipfile.ZipFile(workbook, "a") as z:
        z.writestr("xl/unread.bin", b"not the engine's")
    series = (
        '<c:ser><c:idx val="0"/><c:order val="0"/><c:val><c:numRef><c:f>Sheet1!$A$1</c:f>'
        '<c:numCache><c:ptCount val="1"/><c:pt idx="0"><c:v>3</c:v></c:pt></c:numCache>'
        "</c:numRef></c:val></c:ser>"
    )
    chart = (
        f'<c:chartSpace xmlns:c="{CHART}" xmlns:r="{RELATIONSHIPS}"><c:chart><c:plotArea>'
        f'<c:pieChart><c:varyColors val="1"/>{series}</c:pieChart></c:plotArea></c:chart>'
        '<c:externalData r:id="rIdBook"/></c:chartSpace>'
    )
    package = "http://schemas.openxmlformats.org/package/2006"
    document = tmp_path / "chart.docx"
    drawing_docx(
        live_payload,
        document,
        Drawing(
            f'<a:graphicData uri="{CHART}"><c:chart xmlns:c="{CHART}"'
            f' xmlns:r="{RELATIONSHIPS}" r:id="rIdChart"/></a:graphicData>',
            f'<Relationship Id="rIdChart" Type="{RELATIONSHIPS}/chart"'
            ' Target="charts/chart1.xml"/>',
            {
                "word/charts/chart1.xml": chart.encode(),
                "word/charts/_rels/chart1.xml.rels": (
                    f'<Relationships xmlns="{package}/relationships"><Relationship'
                    f' Id="rIdBook" Type="{RELATIONSHIPS}/package"'
                    ' Target="../embeddings/book.xlsx"/></Relationships>'
                ).encode(),
                "word/embeddings/book.xlsx": workbook.read_bytes(),
            },
            '<Override PartName="/word/charts/chart1.xml" ContentType="application/'
            'vnd.openxmlformats-officedocument.drawingml.chart+xml"/><Default'
            ' Extension="xlsx" ContentType="application/vnd.openxmlformats-'
            'officedocument.spreadsheetml.sheet"/>',
        ),
    )
    words = open_in(apps.WORDS, document, tmp_path / "session")

    save_through_the_engine(words, tmp_path / "out.docx")

    with zipfile.ZipFile(tmp_path / "out.docx") as z:
        [book] = [n for n in z.namelist() if re.search(r"embeddings/[^/]+$", n)]
        assert z.read(book) == workbook.read_bytes()


def test_a_save_keeps_a_metafile(live_payload, tmp_path):
    """It came back as the SVG it is drawn from, and a picture of that: the
    original was looked for with the objects' alone (core 0215)."""
    document = tmp_path / "drawing.docx"
    wmf = thin_pen_wmf()
    wmf_docx(live_payload, document, wmf)
    words = open_in(apps.WORDS, document, tmp_path / "session")

    save_through_the_engine(words, tmp_path / "out.docx")

    with zipfile.ZipFile(tmp_path / "out.docx") as z:
        [picture] = [n for n in z.namelist() if n.startswith("word/media/")]
        assert z.read(picture) == wmf


def test_a_save_keeps_the_picture_beside_an_svg(live_payload, tmp_path):
    """The one for programs that draw no SVG, which was drawn again (core 0215)."""
    document = tmp_path / "drawing.docx"
    svg = (
        b'<svg xmlns="http://www.w3.org/2000/svg" width="10" height="10">'
        b'<rect width="10" height="10" fill="#f00"/></svg>'
    )
    png = solid_png(7, 5, (1, 2, 3))
    picture_docx(
        live_payload,
        document,
        '<a:blip r:embed="rIdPng"><a:extLst><a:ext'
        ' uri="{96DAC541-7B7A-43D3-8B79-37D633B846F1}"><asvg:svgBlip'
        ' xmlns:asvg="http://schemas.microsoft.com/office/drawing/2016/SVG/main"'
        ' r:embed="rIdSvg"/></a:ext></a:extLst></a:blip>',
        f'<Relationship Id="rIdPng" Type="{RELATIONSHIPS}/image" Target="media/i.png"/>'
        f'<Relationship Id="rIdSvg" Type="{RELATIONSHIPS}/image" Target="media/i.svg"/>',
        {"word/media/i.png": png, "word/media/i.svg": svg},
    )
    words = open_in(apps.WORDS, document, tmp_path / "session")

    save_through_the_engine(words, tmp_path / "out.docx")

    with zipfile.ZipFile(tmp_path / "out.docx") as z:
        media = {
            n.rsplit(".", 1)[1]: z.read(n)
            for n in z.namelist()
            if n.startswith("word/media/")
        }
    assert media == {"png": png, "svg": svg}


@pytest.mark.parametrize("name", ["8bit.tif", "picture.bmp"])
def test_a_picture_is_drawn_from_all_its_pixels(live_payload, tmp_path, name):
    document = tmp_path / "picture.docx"
    image_docx(live_payload, document, name, KEPT_PICTURES[name])

    words = open_in(apps.WORDS, document, tmp_path / "session")

    [drawn] = words.media.glob("*.png")
    width, height = struct.unpack(">II", drawn.read_bytes()[16:24])
    assert (width, height) == (2400, 16)
    assert not list(words.media.glob("*.jpg"))


def test_a_saved_presentation_has_nothing_for_a_handout_master_it_lacks(tmp_path):
    """x2t wrote one's relationships and its theme, and not the master itself, in
    every presentation without one: Microsoft's code then refused a signature over
    them (core 0196), and LibreOffice's never minded."""
    saved = make_protected(apps.SLIDES, "pptx", tmp_path, password="")

    names = zipfile.ZipFile(saved).namelist()

    owners = {
        name: name.replace("_rels/", "").removesuffix(".rels")
        for name in names
        if name.endswith(".rels") and name != "_rels/.rels"
    }
    assert [rels for rels, owner in owners.items() if owner not in names] == []
    assert "ppt/theme/theme0.xml" not in names


def test_text_from_right_to_left_is_found_in_the_pdf(tmp_path):
    """Its letters came out from the first to the last where they are drawn
    from the last to the first, and some as others' (sdkjs 0060). With marks of
    one byte among letters of two, and a ligature of two letters."""
    words = ("الحديقة", "مرتين", "(البداية)", "שלום", "גינה,")
    document = tmp_path / "garden.docx"
    write_docx_body(
        payload_mod.resolve().root / "empty" / apps.WORDS.blank,
        document,
        "".join(
            f"<w:p><w:pPr><w:bidi/></w:pPr><w:r><w:rPr><w:rtl/></w:rPr>"
            f"<w:t>{word}</w:t></w:r></w:p>"
            for word in words
        ),
    )
    session = open_in(apps.WORDS, document, tmp_path / "session")
    pdf = tmp_path / "garden.pdf"

    export(session, pdf, apps.WORDS.ids_by_ext["pdf"], None)

    found = _read_text(pdf).decode()
    # The marks that say which way to read are pdftotext's.
    found = re.sub(r"[\u200e\u200f\u202a-\u202e\u2066-\u2069]", "", found)
    for word in words:
        assert re.sub(r"\W", "", word) in found


def _rows_workbook(
    path: pathlib.Path,
    styles: str | None,
    footer: str = "",
    alignment: str = "",
    lines: int = 1,
) -> None:
    """Ten rows of a word each, none given a height; no theme. `alignment`
    is the cells' `<alignment>`, which needs `styles`; `lines` repeats each
    row's word on as many lines."""
    rows = "".join(
        f'<row r="{i}"><c r="A{i}" t="inlineStr"><is><t>'
        + "&#10;".join([f"row{i}"] * lines)
        + "</t></is></c></row>"
        for i in range(1, 11)
    )
    _workbook(path, f"<sheetData>{rows}</sheetData>{footer}", styles, alignment)


def _workbook(
    path: pathlib.Path, sheet: str, styles: str | None, alignment: str = ""
) -> None:
    """A workbook of one sheet, `sheet` the inside of its `<worksheet>`, its
    cells of one style: the font `styles`, or none, and `alignment`; no
    theme."""
    main = "http://schemas.openxmlformats.org/spreadsheetml/2006/main"
    rel = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"
    parts = {
        "[Content_Types].xml": (
            '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
            '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
            '<Default Extension="xml" ContentType="application/xml"/>'
            '<Override PartName="/xl/workbook.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet.main+xml"/>'
            '<Override PartName="/xl/worksheets/sheet1.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.worksheet+xml"/>'
            '<Override PartName="/xl/styles.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.styles+xml"/>'
            "</Types>"
        ),
        "_rels/.rels": (
            '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
            f'<Relationship Id="r" Type="{rel}/officeDocument" Target="xl/workbook.xml"/>'
            "</Relationships>"
        ),
        "xl/workbook.xml": (
            f'<workbook xmlns="{main}" xmlns:r="{rel}"><sheets>'
            '<sheet name="s" sheetId="1" r:id="s"/></sheets></workbook>'
        ),
        "xl/_rels/workbook.xml.rels": (
            '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
            f'<Relationship Id="s" Type="{rel}/worksheet" Target="worksheets/sheet1.xml"/>'
            + (
                f'<Relationship Id="t" Type="{rel}/styles" Target="styles.xml"/>'
                if styles
                else ""
            )
            + "</Relationships>"
        ),
        "xl/worksheets/sheet1.xml": f'<worksheet xmlns="{main}">{sheet}</worksheet>',
    }
    if styles:
        parts["xl/styles.xml"] = (
            f'<styleSheet xmlns="{main}"><fonts count="1"><font>{styles}</font></fonts>'
            '<fills count="1"><fill><patternFill patternType="none"/></fill></fills>'
            '<borders count="1"><border/></borders>'
            '<cellXfs count="1"><xf numFmtId="0" fontId="0" fillId="0" borderId="0">'
            f"{alignment}</xf></cellXfs>"
            "</styleSheet>"
        )
    with zipfile.ZipFile(path, "w") as z:
        for name, text in parts.items():
            z.writestr(name, text)


# Excel 365's printed rows, in dots at 600 dpi (printed-rows.ps1, cells.ps1)
@pytest.mark.parametrize(
    ("styles", "dots"),
    [
        ('<sz val="10"/><name val="Arial"/>', 103),
        # The theme's body font, and there is no theme: Excel 365's, Aptos Narrow
        ('<sz val="11"/><name val="Calibri"/><scheme val="minor"/>', 127),
        (None, 127),
    ],
    ids=["arial", "the-themes-font", "no-styles"],
)
def test_the_rows_of_a_printed_sheet_are_as_high_as_in_excel(tmp_path, styles, dots):
    """Drawn at the height they are printed at, as the pages are cut: they were
    drawn at their height on screen, whole pixels, 19 of them where Excel
    prints Aptos Narrow 11 at 15.24 points."""
    document = tmp_path / "rows.xlsx"
    _rows_workbook(document, styles)
    table = open_in(apps.TABLES, document, tmp_path / "session")
    pdf = tmp_path / "rows.pdf"

    export(table, pdf, apps.TABLES.ids_by_ext["pdf"], None)

    tops = {
        int(m[2]): float(m[1])
        for m in re.finditer(r'yMin="([\d.]+)"[^>]*>row(\d+)<', word_boxes(pdf))
    }
    assert (tops[10] - tops[1]) / 9 == pytest.approx(dots * 72 / 600, abs=0.01)


def test_text_turned_in_a_cell_is_printed(tmp_path):
    """A cell's text turned by 45° is clipped to its row's band, and printed
    that band was as wide as the screen's canvas, a sliver beside the page:
    the text was in the PDF, and nothing showed (sdkjs 0086). The same rows,
    flat and turned, leave about as much ink."""
    inks = []
    for name, alignment in (("flat", ""), ("turned", '<alignment textRotation="45"/>')):
        document = tmp_path / f"{name}.xlsx"
        _rows_workbook(
            document, '<sz val="10"/><name val="Arial"/>', alignment=alignment
        )
        table = open_in(apps.TABLES, document, tmp_path / name)
        pdf = tmp_path / f"{name}.pdf"
        export(table, pdf, apps.TABLES.ids_by_ext["pdf"], None)
        inks.append(dark_pixels(pdf))

    flat, turned = inks

    assert turned > flat / 2


def test_a_wrapped_rows_lines_are_printed_as_in_excel(tmp_path):
    """Excel prints a wrapped row at its lines times the line it prints its
    font at, and its lines as far apart: Verdana 10 at 108 dots a line, a
    row of four at 432 (2026-11-29, a workbook made by Excel). They were
    printed as far apart as the screen has them, whole pixels, and a sheet
    of wrapped text ran onto a page more (sdkjs 0087). Arial 10 is 103."""
    document = tmp_path / "wrapped.xlsx"
    _rows_workbook(
        document,
        '<sz val="10"/><name val="Arial"/>',
        alignment='<alignment wrapText="1"/>',
        lines=3,
    )
    table = open_in(apps.TABLES, document, tmp_path / "session")
    pdf = tmp_path / "wrapped.pdf"

    export(table, pdf, apps.TABLES.ids_by_ext["pdf"], None)

    tops: dict[int, list[float]] = {}
    for m in re.finditer(r'yMin="([\d.]+)"[^>]*>row(\d+)<', word_boxes(pdf)):
        tops.setdefault(int(m[2]), []).append(float(m[1]))
    line = 103 * 72 / 600
    assert tops[1][1] - tops[1][0] == pytest.approx(line, abs=0.01)
    assert (tops[10][0] - tops[1][0]) / 9 == pytest.approx(3 * line, abs=0.01)


def _page_of(pdf: pathlib.Path, word: str) -> int:
    """The number of the PDF's page `word` is printed on."""
    pages = word_boxes(pdf).split("<page ")[1:]
    return next(n for n, page in enumerate(pages, 1) if f">{word}<" in page)


def test_a_sheet_is_printed_down_then_over(tmp_path):
    """Excel prints a sheet's pages down, then over, which is what a sheet
    says when it says nothing (ECMA-376's `pageOrder`): the rows below
    before the columns to the right. They were printed over, then down
    (sdkjs 0088)."""
    cols = '<cols><col min="1" max="2" width="60" customWidth="1"/></cols>'
    rows = (
        '<row r="1"><c r="A1" t="inlineStr"><is><t>topleft</t></is></c>'
        '<c r="B1" t="inlineStr"><is><t>topright</t></is></c></row>'
        '<row r="200"><c r="A200" t="inlineStr"><is><t>bottomleft</t></is></c></row>'
    )
    document = tmp_path / "pages.xlsx"
    _workbook(document, f"{cols}<sheetData>{rows}</sheetData>", None)
    table = open_in(apps.TABLES, document, tmp_path / "session")
    pdf = tmp_path / "pages.pdf"

    export(table, pdf, apps.TABLES.ids_by_ext["pdf"], None)

    assert _page_of(pdf, "topleft") == 1
    assert _page_of(pdf, "bottomleft") < _page_of(pdf, "topright")


def test_a_wrapped_rows_height_from_its_file_is_printed_fitted_again(tmp_path):
    """Excel fits a row again on paper unless its height is its own (a
    custom one), whatever height the file gives it: a wrapped row at its
    lines times its line (2026-11-29, a public workbook whose every row the
    file made 25.5 points, printed at 14.5 and 26.2). Such a row kept the
    file's height, and a sheet of them ran onto pages more (sdkjs 0088)."""
    rows = "".join(
        f'<row r="{i}" ht="60"><c r="A{i}" t="inlineStr"><is><t>'
        + "&#10;".join([f"row{i}"] * 2)
        + "</t></is></c></row>"
        for i in range(1, 11)
    )
    document = tmp_path / "fitted.xlsx"
    _workbook(
        document,
        f"<sheetData>{rows}</sheetData>",
        '<sz val="10"/><name val="Arial"/>',
        '<alignment wrapText="1"/>',
    )
    table = open_in(apps.TABLES, document, tmp_path / "session")
    pdf = tmp_path / "fitted.pdf"

    export(table, pdf, apps.TABLES.ids_by_ext["pdf"], None)

    tops: dict[int, list[float]] = {}
    for m in re.finditer(r'yMin="([\d.]+)"[^>]*>row(\d+)<', word_boxes(pdf)):
        tops.setdefault(int(m[2]), []).append(float(m[1]))
    assert (tops[10][0] - tops[1][0]) / 9 == pytest.approx(2 * 103 * 72 / 600, abs=0.01)


def test_a_column_wider_than_the_page_is_printed_cut_at_its_edge(tmp_path):
    """Excel prints a column wider than the page on one page, cut at its
    edge, and nothing of the rest (2026-11-29, a public workbook's column of
    513 points on 494). It was printed on as many pages as it took (sdkjs
    0088)."""
    cols = '<cols><col min="1" max="1" width="150" customWidth="1"/></cols>'
    rows = '<row r="1"><c r="A1" t="inlineStr"><is><t>wide</t></is></c></row>'
    document = tmp_path / "wide.xlsx"
    _workbook(document, f"{cols}<sheetData>{rows}</sheetData>", None)
    table = open_in(apps.TABLES, document, tmp_path / "session")
    pdf = tmp_path / "wide.pdf"

    export(table, pdf, apps.TABLES.ids_by_ext["pdf"], None)

    assert word_boxes(pdf).count("<page ") == 1


def test_a_sheets_blank_pages_are_not_printed(tmp_path):
    """Excel prints no page that nothing is drawn on (2026-11-29, a public
    workbook: of a column of pages the overflow of a heading ran into, the
    one it ran into, not the two below). Two words in opposite corners of a
    sheet two columns and some bands of rows big: two pages, where every
    page of the grid was printed (sdkjs 0089)."""
    cols = '<cols><col min="1" max="2" width="60" customWidth="1"/></cols>'
    rows = (
        '<row r="1"><c r="A1" t="inlineStr"><is><t>topleft</t></is></c></row>'
        '<row r="200"><c r="B200" t="inlineStr"><is><t>bottomright</t></is></c></row>'
    )
    document = tmp_path / "blank.xlsx"
    _workbook(document, f"{cols}<sheetData>{rows}</sheetData>", None)
    table = open_in(apps.TABLES, document, tmp_path / "session")
    pdf = tmp_path / "blank.pdf"

    export(table, pdf, apps.TABLES.ids_by_ext["pdf"], None)

    assert word_boxes(pdf).count("<page ") == 2
    assert (_page_of(pdf, "topleft"), _page_of(pdf, "bottomright")) == (1, 2)


def test_an_unwrapped_line_break_is_printed_on_one_line(tmp_path):
    """A line break in a cell that does not wrap is not drawn, and Excel
    prints its row at one line, the sheet's default height notwithstanding
    (2026-11-29, a Google Sheets export: a custom default of 15.75 points,
    rows of Arial 10 printed at 12.36). Such a row kept the sheet's height,
    a page holding a fifth fewer rows (sdkjs 0090)."""
    rows = "".join(
        f'<row r="{i}"><c r="A{i}" t="inlineStr"><is><t>row{i}&#10;more</t></is></c></row>'
        for i in range(1, 11)
    )
    document = tmp_path / "breaks.xlsx"
    _workbook(
        document,
        '<sheetFormatPr customHeight="1" defaultRowHeight="15.75"/>'
        f"<sheetData>{rows}</sheetData>",
        '<sz val="10"/><name val="Arial"/>',
    )
    table = open_in(apps.TABLES, document, tmp_path / "session")
    pdf = tmp_path / "breaks.pdf"

    export(table, pdf, apps.TABLES.ids_by_ext["pdf"], None)

    tops = {
        int(m[2]): float(m[1])
        for m in re.finditer(r'yMin="([\d.]+)"[^>]*>row(\d+)', word_boxes(pdf))
    }
    assert (tops[10] - tops[1]) / 9 == pytest.approx(103 * 72 / 600, abs=0.01)


def test_a_tab_in_a_cell_changes_no_letter_after_it(tmp_path):
    """A tab, which Liberation Sans maps in its Mac Roman table alone, left
    the font on that table, and the text shaped after it was read through
    it: é, U+00E9, as Mac Roman's 0xE9, È (2026-11-29, a public workbook's
    "Création", core 0223). The same rows apart by tabs and by spaces draw
    the row after them alike."""
    pdftoppm = shutil.which("pdftoppm")
    if pdftoppm is None:
        pytest.skip("no pdftoppm to draw the PDF's page")
    pictures = []
    for name, between in (("tabs", "&#9;"), ("spaces", " ")):
        rows = "".join(
            f'<row r="{i}"><c r="A{i}" t="inlineStr"><is><t xml:space="preserve">'
            f"{text}</t></is></c></row>"
            for i, text in enumerate(
                (f"one{between}tab", f"two{between}tabs", "Création été"), 1
            )
        )
        document = tmp_path / f"{name}.xlsx"
        _workbook(
            document,
            f"<sheetData>{rows}</sheetData>",
            '<sz val="10"/><name val="Arial"/>',
        )
        table = open_in(apps.TABLES, document, tmp_path / name)
        pdf = tmp_path / f"{name}.pdf"
        export(table, pdf, apps.TABLES.ids_by_ext["pdf"], None)
        box = re.search(
            r'xMin="([\d.]+)" yMin="([\d.]+)" xMax="([\d.]+)" yMax="([\d.]+)">Création<',
            word_boxes(pdf),
        )
        x0, y0, x1, y1 = (round(float(v) * 2) for v in box.groups())
        pictures.append(
            subprocess.run(
                [
                    pdftoppm,
                    "-gray",
                    "-r",
                    "144",
                    "-singlefile",
                    "-x",
                    str(x0),
                    "-y",
                    str(y0),
                    "-W",
                    str(x1 - x0),
                    "-H",
                    str(y1 - y0),
                    str(pdf),
                ],
                capture_output=True,
                check=True,
            ).stdout
        )

    assert pictures[0] == pictures[1]


def test_a_printed_sheet_names_its_workbook_where_its_footer_says(tmp_path):
    """&F, the file's name, was printed as nothing: converting, the engine
    is told no name. It is now given the document's (sdkjs 0068)."""
    document = tmp_path / "accounts 2026.xlsx"
    _rows_workbook(
        document,
        None,
        footer="<headerFooter><oddFooter>&amp;L&amp;F</oddFooter></headerFooter>",
    )
    table = open_in(apps.TABLES, document, tmp_path / "session")
    pdf = tmp_path / "rows.pdf"

    export(table, pdf, apps.TABLES.ids_by_ext["pdf"], None)

    assert "accounts 2026.xlsx" in _read_text(pdf).decode()


def test_a_charts_title_with_no_text_is_offices_in_a_pdf(tmp_path):
    """A chart's title and an axis's, there with no text of theirs, read
    "Chart Title" and "Axis Title" as Office prints them. Converting, nothing
    translates them, and the PDF had the editor's keys: "Diagram Title" and
    "Y Axis"."""
    document = tmp_path / "bars.docx"
    chart_docx(payload_mod.resolve().root, document, untitled_bars())
    words = open_in(apps.WORDS, document, tmp_path / "session")
    pdf = tmp_path / "bars.pdf"

    export(words, pdf, apps.WORDS.ids_by_ext["pdf"], None)

    said = " ".join(_read_text(pdf).decode().split())
    assert "Chart Title" in said
    assert "Axis Title" in said
    assert "Diagram" not in said


@pytest.mark.parametrize(
    ("values", "format_code", "printed"),
    [
        # PowerPoint's sample: 58.57 %, rounded alone 59, and the four 101.
        ((8.2, 3.2, 1.4, 1.2), None, ["58%", "23%", "10%", "9%"]),
        # Equal shares: the first takes the point that is missing...
        ((1, 1, 1), None, ["34%", "33%", "33%"]),
        # ...or gives back the one too many.
        ((1, 1, 1, 1, 1, 1), None, ["16%", "16%", "17%", "17%", "17%", "17%"]),
        # A format of the labels' own is theirs, and nothing is moved.
        ((1, 1, 1), "0.0%", ["33.3%", "33.3%", "33.3%"]),
    ],
)
def test_a_pies_percentages_add_up_to_100_as_in_office(
    tmp_path, values, format_code, printed
):
    """Office rounds a pie's percentages to whole ones and then moves, a
    point at a time, the one rounding moved furthest, the first of equals
    first, until they make 100. Each was rounded on its own: the sample's
    four made 101, a format of the labels' own was not read."""
    document = tmp_path / "pie.docx"
    chart_docx(payload_mod.resolve().root, document, percent_pie(values, format_code))
    words = open_in(apps.WORDS, document, tmp_path / "session")
    pdf = tmp_path / "pie.pdf"

    export(words, pdf, apps.WORDS.ids_by_ext["pdf"], None)

    # In the page's order, not the slices'.
    said = _read_text(pdf).decode().split()
    assert sorted(w for w in said if w.endswith("%")) == sorted(printed)


def test_a_charts_plot_area_is_where_offices_is(tmp_path):
    """Office lays a chart out with its parts 6.5 points apart and from the
    frame: under the category labels, 6.5 points; above them, 0.6 of their
    size from the axis; at the top, the value labels' overhang. Asked of
    PowerPoint (2026-11-27), its sample columns with neither title nor legend
    leave 38.7 points of a frame's height out of the plot, at any height:
    the labels 6 and 0 are that much less than the frame's height apart. Ours
    left 8.4 points more, in pixels of its own."""
    document = tmp_path / "columns.docx"
    chart_docx(payload_mod.resolve().root, document, sample_columns())
    words = open_in(apps.WORDS, document, tmp_path / "session")
    pdf = tmp_path / "columns.pdf"

    export(words, pdf, apps.WORDS.ids_by_ext["pdf"], None)

    tops = {
        word: float(top)
        for top, word in re.findall(
            r'yMin="([\d.]+)"[^>]*>([^<]*)</word>', word_boxes(pdf)
        )
        if word in {"0", "6"}
    }
    frame = 3200400 / 12700  # the drawing's height, in points
    assert tops["0"] - tops["6"] == pytest.approx(frame - 38.7, abs=1.5)


def _chart_words(
    tmp_path, chart: str, size=(5486400, 3200400)
) -> list[tuple[float, float, str]]:
    """`chart` in a document, printed: its words, as (left, top, text)."""
    document = tmp_path / "chart.docx"
    chart_docx(payload_mod.resolve().root, document, chart, size)
    words = open_in(apps.WORDS, document, tmp_path / "session")
    pdf = tmp_path / "chart.pdf"
    export(words, pdf, apps.WORDS.ids_by_ext["pdf"], None)
    return [
        (float(left), float(top), word)
        for left, top, word in re.findall(
            r'xMin="([\d.]+)" yMin="([\d.]+)"[^>]*>([^<]*)</word>', word_boxes(pdf)
        )
    ]


@pytest.mark.parametrize(
    ("chart", "size", "labels"),
    [
        # 468 points wide, as many steps as a vertical axis: 43 points apart.
        (
            sample_columns("bar", top=4.5, categories=("A", "B", "C", "D")),
            (468, 252),
            "0 0.5 1 1.5 2 2.5 3 3.5 4 4.5 5",
        ),
        # PowerPoint's sample as bars, 300 by 200 points: 1 apart would be 35.
        (sample_columns("bar"), (300, 200), "0 2 4 6"),
    ],
    ids=["wide", "short"],
)
def test_a_horizontal_value_axis_steps_as_offices(tmp_path, chart, size, labels):
    """Office gives a horizontal value axis the step it gives a vertical one,
    then widens it until its labels are 3 to 3.3 times their size apart
    (measured in PowerPoint, 2026-11-27, from 150 to 750 points long). Ours
    widened every horizontal axis, and never for its length: bars of 4.5
    went by 1, and a short axis by 1, its labels crowded."""
    width, height = size
    said = _chart_words(tmp_path, chart, (width * 12700, height * 12700))

    numbers = [
        (left, top, word) for left, top, word in said if re.fullmatch(r"[\d.]+", word)
    ]
    # The axis's row, under the bars; the categories' numbers are beside them.
    bottom = max(top for _, top, _ in numbers)
    axis = sorted((left, word) for left, top, word in numbers if top == bottom)
    assert " ".join(word for _, word in axis) == labels


def test_a_legends_entries_are_as_far_apart_as_offices(tmp_path):
    """Office puts a column of legend entries 4.8 points further apart than
    their text is tall: 19.2 points for Arial at 12 (PowerPoint, 2026-11-27,
    from 9 to 18 points). Ours were the text's height apart, 13.8."""
    said = _chart_words(tmp_path, sample_columns(legend="r"))

    tops = sorted(top for _, top, word in said if word == "Series")
    assert len(tops) == 3
    assert [b - a for a, b in itertools.pairwise(tops)] == pytest.approx(
        [19.2, 19.2], abs=1
    )


def test_a_doughnut_is_as_large_as_a_pie(tmp_path):
    """Office draws a doughnut as large as a pie in the same frame, both 0.866
    of the size they have without labels when their labels are not inside the
    slices (PowerPoint, 2026-11-27, from 250 to 430 points wide): here 11
    points from the frame, 252 high, so 199 points across. Ours shrank a pie
    to 0.85, and a doughnut not at all, 230 points."""
    pdftoppm = shutil.which("pdftoppm")
    if pdftoppm is None:
        pytest.skip("no pdftoppm to draw the PDF's page")
    widths = []
    for name, hole in (("pie", None), ("doughnut", 50)):
        document = tmp_path / f"{name}.docx"
        chart_docx(payload_mod.resolve().root, document, labelled_ring(hole))
        words = open_in(apps.WORDS, document, tmp_path / name)
        pdf = tmp_path / f"{name}.pdf"
        export(words, pdf, apps.WORDS.ids_by_ext["pdf"], None)
        subprocess.run(
            [
                pdftoppm,
                "-png",
                "-r",
                "72",
                "-singlefile",
                str(pdf),
                str(tmp_path / name),
            ],
            check=True,
        )
        box = colour_box(str(tmp_path / f"{name}.png"), (255, 0, 0))
        assert box is not None, f"no {name}"
        left, _, right, _ = box
        widths.append(right - left + 1)

    assert widths == pytest.approx([0.866 * (3200400 / 12700 - 22)] * 2, abs=1.5)


def _inflated(raw: bytes) -> str:
    """A PDF stream, inflated; nothing for one that is not deflated (an image's)."""
    try:
        return zlib.decompress(raw).decode("latin-1")
    except zlib.error:
        return ""


def _page_streams(pdf: pathlib.Path) -> str:
    """What a PDF's streams say, the page content among them."""
    streams = re.findall(
        rb"stream\r?\n(.*?)\r?\nendstream", pdf.read_bytes(), re.DOTALL
    )
    return "\n".join(_inflated(raw) for raw in streams)


MATH = "http://schemas.openxmlformats.org/officeDocument/2006/math"


def test_an_equations_exponent_is_of_offices_size(tmp_path):
    """Office sets a script at 73 % of its base, down to a half point, as
    Cambria Math's MATH table has it: a 10-point b² has its 2 at 7 points in
    Word's PDFs. It was 76 %, to the nearest half point: 7.5."""
    run = '<m:r><w:rPr><w:sz w:val="20"/></w:rPr><m:t>{}</m:t></m:r>'
    body = (
        f'<w:p><m:oMath xmlns:m="{MATH}"><m:sSup><m:e>{run.format("b")}</m:e>'
        f"<m:sup>{run.format(2)}</m:sup></m:sSup></m:oMath></w:p>"
    )
    words = open_in(apps.WORDS, with_body(tmp_path, body), tmp_path / "session")
    pdf = tmp_path / "equation.pdf"

    export(words, pdf, apps.WORDS.ids_by_ext["pdf"], None)

    sizes = {float(size) for size in re.findall(r"([\d.]+) Tf", _page_streams(pdf))}
    assert sizes == {10.0, 7.0}, sizes


def _dashes(pdf: pathlib.Path) -> list[list[float]]:
    """The dash patterns a PDF's pages set, each in units of its gap."""
    found = []
    for dash in re.findall(r"\[([\d. ]+)\]\s*[\d.]+\s+d", _page_streams(pdf)):
        parts = [float(p) for p in dash.split()]
        found.append([round(p / parts[1], 1) for p in parts])
    return found


def test_a_dashed_or_dotted_border_is_printed_with_words_dashes(tmp_path):
    """Asked of Word (2026-11-27): a dashed border is dashes three widths long
    and gaps of one, a dotted one dots and gaps of one width. They were printed
    as solid lines: the style was kept (sdkjs 0049), and not drawn."""
    borders = "".join(
        f'<w:p><w:pPr><w:pBdr><w:bottom w:val="{style}" w:sz="12" w:space="1"'
        f' w:color="000000"/></w:pBdr></w:pPr><w:r><w:t>{style}</w:t></w:r></w:p>'
        for style in ("dashed", "dotted")
    )
    words = open_in(apps.WORDS, with_body(tmp_path, borders), tmp_path / "session")
    pdf = tmp_path / "borders.pdf"

    export(words, pdf, apps.WORDS.ids_by_ext["pdf"], None)

    dashes = _dashes(pdf)
    assert [3.0, 1.0] in dashes
    assert [1.0, 1.0] in dashes


def test_a_double_border_is_printed_as_words_two_lines(tmp_path):
    """Word prints a double border as two lines of its size with a gap of the
    same (2026-11-28, a table's): here two lines of 1.5 points whose middles
    are 3 points apart, 6 pixels at 144 dpi. It was printed as one line."""
    pdftoppm = shutil.which("pdftoppm")
    if pdftoppm is None:
        pytest.skip("no pdftoppm to draw the PDF's page")
    body = (
        '<w:p><w:pPr><w:pBdr><w:bottom w:val="double" w:sz="12" w:space="4"'
        ' w:color="000000"/></w:pBdr></w:pPr><w:r><w:t>double</w:t></w:r></w:p>'
    )
    words = open_in(apps.WORDS, with_body(tmp_path, body), tmp_path / "session")
    pdf = tmp_path / "double.pdf"
    export(words, pdf, apps.WORDS.ids_by_ext["pdf"], None)
    subprocess.run(
        [pdftoppm, "-png", "-r", "144", "-singlefile", str(pdf), str(tmp_path / "p")],
        check=True,
    )

    *_, (first, first_h), (second, second_h) = bands(ink_rows(str(tmp_path / "p.png")))

    assert first_h <= 4
    assert second_h <= 4
    assert 5 <= second - first <= 7


def test_text_turned_down_in_a_cell_is_printed_turned(tmp_path):
    """Word writes `tbRlV` for a cell's text turned downwards (its
    `Range.Orientation = 1`), and prints its Latin text as `tbRl`'s, turned a
    quarter clockwise. It was printed flat."""
    body = (
        '<w:tbl><w:tblPr><w:tblW w:w="0" w:type="auto"/></w:tblPr>'
        '<w:tblGrid><w:gridCol w:w="1500"/></w:tblGrid>'
        '<w:tr><w:trPr><w:trHeight w:val="2500"/></w:trPr><w:tc><w:tcPr>'
        '<w:tcW w:w="1500" w:type="dxa"/><w:textDirection w:val="tbRlV"/></w:tcPr>'
        "<w:p><w:r><w:t>Downwards</w:t></w:r></w:p></w:tc></w:tr></w:tbl><w:p/>"
    )
    words = open_in(apps.WORDS, with_body(tmp_path, body), tmp_path / "session")
    pdf = tmp_path / "turned.pdf"
    export(words, pdf, apps.WORDS.ids_by_ext["pdf"], None)

    x0, y0, x1, y1 = (
        float(v)
        for v in re.search(
            r'xMin="([\d.]+)" yMin="([\d.]+)" xMax="([\d.]+)" yMax="([\d.]+)">Downwards<',
            word_boxes(pdf),
        ).groups()
    )

    assert y1 - y0 > 2 * (x1 - x0)


WPS = "http://schemas.microsoft.com/office/word/2010/wordprocessingShape"
PIC = "http://schemas.openxmlformats.org/drawingml/2006/picture"
# Office's Adjacency theme's: the texture in two near tones of its dark colour.
DUOTONE = '<a:duotone><a:srgbClr val="6D634B"/><a:srgbClr val="6D634B"/></a:duotone>'


def _duotone_docx(tmp_path: pathlib.Path, tiled: bool) -> pathlib.Path:
    """A shape filled with a texture in two tones, tiled as a theme's are; or
    a picture, stretched, in the same two."""
    blip = f'<a:blip xmlns:r="{RELATIONSHIPS}" r:embed="rIdTexture">{DUOTONE}</a:blip>'
    if tiled:
        graphic = (
            f'<a:graphicData uri="{WPS}"><wps:wsp xmlns:wps="{WPS}"><wps:cNvSpPr/>'
            f'<wps:spPr><a:xfrm><a:off x="0" y="0"/><a:ext cx="914400" cy="914400"/></a:xfrm>'
            f'<a:prstGeom prst="rect"><a:avLst/></a:prstGeom><a:blipFill>{blip}'
            '<a:tile tx="0" ty="0" sx="32000" sy="32000" flip="none" algn="tl"/>'
            "</a:blipFill></wps:spPr><wps:bodyPr/></wps:wsp></a:graphicData>"
        )
    else:
        graphic = (
            f'<a:graphicData uri="{PIC}"><pic:pic xmlns:pic="{PIC}"><pic:nvPicPr>'
            '<pic:cNvPr id="902" name="p"/><pic:cNvPicPr/></pic:nvPicPr>'
            f"<pic:blipFill>{blip}<a:stretch><a:fillRect/></a:stretch></pic:blipFill>"
            '<pic:spPr><a:xfrm><a:off x="0" y="0"/><a:ext cx="914400" cy="914400"/></a:xfrm>'
            '<a:prstGeom prst="rect"><a:avLst/></a:prstGeom></pic:spPr></pic:pic>'
            "</a:graphicData>"
        )
    document = tmp_path / "duotone.docx"
    drawing_docx(
        payload_mod.resolve().root,
        document,
        Drawing(
            graphic=graphic,
            rels=f'<Relationship Id="rIdTexture" Type="{RELATIONSHIPS}/image"'
            ' Target="media/texture.png"/>',
            parts={"word/media/texture.png": solid_png(8, 8, (255, 255, 255))},
            types='<Default Extension="png" ContentType="image/png"/>',
        ),
    )
    return document


@pytest.mark.parametrize("tiled", [True, False], ids=["texture", "picture"])
def test_a_texture_in_two_tones_is_printed_in_them(tmp_path, tiled):
    """A theme's texture in two tones of its colour (Office's Adjacency report,
    its cover) was printed as the picture itself, black and white: it is the
    colour between them now. A picture stretched in two tones, a photograph
    recoloured, stays a picture."""
    words = open_in(apps.WORDS, _duotone_docx(tmp_path, tiled), tmp_path / "session")
    pdf = tmp_path / "duotone.pdf"

    export(words, pdf, apps.WORDS.ids_by_ext["pdf"], None)

    drawn = _page_streams(pdf)
    olive = re.search(r"0\.42\d+ 0\.38\d+ 0\.29\d+ rg", drawn)
    if tiled:
        assert olive
        assert "Do" not in drawn
    else:
        assert not olive
        # The picture, as an image or as the pattern our PDFs draw one with
        assert " Do" in drawn or "/Pattern cs" in drawn
