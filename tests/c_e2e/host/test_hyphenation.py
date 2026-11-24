"""Automatic hyphenation, with the patterns the payload ships."""

from __future__ import annotations

import shutil
import subprocess
import zipfile

import pytest
from support.blank import DOCUMENT, blank, with_body

from libera.host import apps
from libera.host.convert import export
from libera.host.session import SESSIONS

DOC = "Asc.editor.WordControl.m_oLogicDocument"
# The first paragraph's words, with a hyphen wherever the engine may break.
BREAKS = f"""() => {DOC}.Content[0].Content.flatMap((run) => run.Content ?? [])
  .filter((item) => item.IsText?.())
  .map((item) => String.fromCodePoint(item.GetCodePoint())
    + (item.isHyphenAfter() ? "-" : "")).join("")"""
WORD = "anticonstitutionnellement"


def hyphenated(tmp_path, body):
    """A French document that asks for automatic hyphenation."""
    document = blank(tmp_path, "<w:autoHyphenation/>")
    with_text = with_body(tmp_path, body)
    with zipfile.ZipFile(with_text) as z:
        text = z.read(DOCUMENT)
    path = tmp_path / "hyphenated.docx"
    with zipfile.ZipFile(document) as zin, zipfile.ZipFile(path, "w") as zout:
        for item in zin.infolist():
            zout.writestr(item, text if item.filename == DOCUMENT else zin.read(item))
    return path


def test_words_are_hyphenated_in_the_editor_and_in_the_pdf(editor_with, tmp_path):
    """Nothing was: no patterns shipped, and the editor asked for them at
    /dictionariesfr_FR/, the slash missing. x2t has its own way to them."""
    run = '<w:r><w:rPr><w:lang w:val="fr-FR"/></w:rPr><w:t>%s</w:t></w:r>'
    # Narrow enough that most of a word is left over at the end of a line.
    narrow = '<w:pPr><w:ind w:right="1200"/></w:pPr>'
    body = "<w:p>" + narrow + run % " ".join([WORD] * 12) + "</w:p>"
    editor = editor_with([], document=hyphenated(tmp_path, body))

    editor.frame.wait_for_function(f"() => ({BREAKS})().includes('-')")
    assert editor.frame.evaluate(BREAKS).startswith("an-ti-cons-ti-tu-tion-nel-le-ment")
    assert editor.report()["errors"] == []

    pdftotext = shutil.which("pdftotext")
    if pdftotext is None:
        pytest.skip("no pdftotext to read the PDF's text layer")
    pdf = tmp_path / "hyphenated.pdf"
    export(SESSIONS["0"], pdf, apps.WORDS.ids_by_ext["pdf"], None)
    # -layout: without it pdftotext joins what a hyphen splits.
    text = subprocess.run(
        [pdftotext, "-layout", str(pdf), "-"],
        capture_output=True,
        text=True,
        check=True,
    ).stdout
    assert [line for line in text.split("\n") if line.rstrip().endswith("-")], text
