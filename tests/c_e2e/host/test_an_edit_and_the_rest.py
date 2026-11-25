"""An edit taken back, and a save: the document is as a save with no edit in it
leaves it. The change log is the editor's own, and is replayed as any is."""

from __future__ import annotations

import re
import shutil
import time
import zipfile
from typing import TYPE_CHECKING

import pytest
from support import probes, repo_root

from libera.host.saving import SaveRequest, save_document
from libera.host.session import SESSIONS

if TYPE_CHECKING:
    from pathlib import Path


SOME = {
    "word": ("paragraph", "run", "inside", "table", "control"),
    "slides": ("shape", "letters", "box", "chart", "named"),
    "cells": ("font", "alignment", "list", "name"),
}


def typed_and_taken_back(editor, kind: str) -> None:
    if kind == "word":
        editor.press("ControlOrMeta+Home")
        editor.page.keyboard.type("Z")
        time.sleep(0.5)
        editor.page.keyboard.press("Backspace")
    elif kind == "slides":
        editor.frame.evaluate("() => Asc.editor.AddSlide(0)")
        time.sleep(0.5)
        editor.frame.evaluate("() => Asc.editor.DeleteSlide()")
    else:
        editor.frame.evaluate(
            "() => { Asc.editor.asc_setCellBold(true); Asc.editor.asc_setCellBold(false); }"
        )


# What is numbered again at each save, and what a save says of itself.
NUMBERED = re.compile(
    r' (?:w14:paraId|w14:textId|w:rsid\w*|id|fullDate|w:fullDate)="[^"]*"'
)


def contents(path: Path) -> dict[str, str]:
    with zipfile.ZipFile(path) as z:
        return {
            n: NUMBERED.sub("", z.read(n).decode())
            for n in z.namelist()
            if n.endswith(".xml") and not n.startswith("docProps/")
        }


@pytest.mark.parametrize("name", SOME)
def test_an_edit_taken_back_leaves_the_rest(editor_with, tmp_path, name):
    kind = probes.KINDS[name]
    of_each = [
        [p for p in probes.listed() if p.host == host][:8] for host in SOME[name]
    ]
    document = kind.build(
        tmp_path / f"probes.{kind.extension}",
        list(enumerate(p for some in of_each for p in some)),
    )
    (tmp_path / "unedited").mkdir()
    unedited = tmp_path / f"unedited.{kind.extension}"
    shutil.copy(probes.saved(kind, document, tmp_path / "unedited"), unedited)

    editor = editor_with([], document)
    typed_and_taken_back(editor, name)
    session = SESSIONS["0"]
    log = session.change_log.path
    deadline = time.monotonic() + 30
    while not (log.exists() and log.stat().st_size) and time.monotonic() < deadline:
        time.sleep(0.5)
    time.sleep(1)
    assert log.stat().st_size, "the edit never reached the log"
    # As the editor has it, and not merged with the file: that is the last test's.
    for opened in session.doc.glob("opened.*"):
        opened.unlink()
    assert save_document(session, SaveRequest())["error"] == 0

    now, then = contents(session.document), contents(unedited)
    assert set(now) == set(then)
    assert [part for part in now if now[part] != then[part]] == []


ODF = "urn:oasis:names:tc:opendocument:xmlns:"
SPACES = " ".join(
    f'xmlns:{p}="{ODF}{n}:1.0"'
    for p, n in {
        **{n: n for n in ("office", "style", "text", "table")},
        "draw": "drawing",
        "fo": "xsl-fo-compatible",
        "svg": "svg-compatible",
    }.items()
)
# What the editor has no place for, in each: an overline, a validation, a shape.
BODIES = {
    "odt": '<office:text><text:p text:style-name="P">a <text:span text:style-name="S">kept'
    "</text:span></text:p></office:text>",
    "ods": '<office:spreadsheet><table:table table:name="T"><table:table-column/><table:table-row>'
    '<table:table-cell table:style-name="C" table:content-validation-name="none"'
    ' office:value-type="string"><text:p>kept</text:p></table:table-cell></table:table-row>'
    "</table:table></office:spreadsheet>",
    "odp": '<office:presentation><draw:page draw:name="P" draw:master-page-name="M">'
    '<draw:custom-shape draw:style-name="G" svg:x="1cm" svg:y="1cm" svg:width="9cm"'
    ' svg:height="3cm"><text:p>kept</text:p><draw:enhanced-geometry draw:type="rectangle"'
    ' svg:viewBox="0 0 21600 21600" draw:enhanced-path="M 0 0 L 21600 0 21600 21600 0 21600 0 0'
    ' Z N"/></draw:custom-shape></draw:page></office:presentation>',
}
AUTOMATIC = (
    '<style:style style:name="P" style:family="paragraph"><style:paragraph-properties'
    ' fo:hyphenation-keep="page"/></style:style><style:style style:name="S" style:family="text">'
    '<style:text-properties style:text-overline-style="solid"/></style:style><style:style'
    ' style:name="C" style:family="table-cell"><style:table-cell-properties'
    ' style:print-content="false"/></style:style><style:style style:name="G"'
    ' style:family="graphic"><style:graphic-properties draw:caption-gap="1cm"/></style:style>'
)
EDITS = {
    "odt": "",
    "ods": "Asc.editor.wbModel.getActiveWs().getRange2('A2').setValue('Zqx');",
    "odp": "const d = Asc.editor.WordControl.m_oLogicDocument;"
    " const s = d.Slides[0].cSld.spTree[0]; d.StartAction(0);"
    " s.getDocContent().Content[0].Content.find(r => r.AddText && r.Content.length > 2)"
    ".AddText('Zqx', 1); d.Recalculate(); d.FinalizeAction(); d.UpdateUndoRedo();",
}


def opendocument(path: Path) -> Path:
    kind = path.suffix[1:]
    mime = "application/vnd.oasis.opendocument." + {
        "odt": "text", "ods": "spreadsheet", "odp": "presentation",
    }[kind]  # fmt: skip
    entry = '<manifest:file-entry manifest:full-path="{}" manifest:media-type="{}"/>'
    with zipfile.ZipFile(path, "w") as z:
        z.writestr("mimetype", mime)
        z.writestr(
            "content.xml",
            f'<office:document-content {SPACES} office:version="1.3"><office:automatic-styles>'
            f"{AUTOMATIC}</office:automatic-styles><office:body>{BODIES[kind]}</office:body>"
            "</office:document-content>",
        )
        z.writestr(
            "styles.xml",
            f'<office:document-styles {SPACES} office:version="1.3"><office:styles/>'
            '<office:automatic-styles><style:page-layout style:name="L"/>'
            '</office:automatic-styles><office:master-styles><style:master-page style:name="M"'
            ' style:page-layout-name="L"/></office:master-styles></office:document-styles>',
        )
        z.writestr(
            "META-INF/manifest.xml",
            f'<manifest:manifest xmlns:manifest="{ODF}manifest:1.0">{entry.format("/", mime)}'
            f"{entry.format('content.xml', 'text/xml')}{entry.format('styles.xml', 'text/xml')}"
            "</manifest:manifest>",
        )
    return path


@pytest.mark.parametrize("kind", BODIES)
def test_an_edit_of_an_opendocument_file_is_all_that_changes(
    editor_with, tmp_path, kind
):
    document = opendocument(tmp_path / f"document.{kind}")
    with zipfile.ZipFile(document) as z:
        before = z.read("content.xml").decode()
    editor = editor_with([], document)
    if kind == "odt":
        editor.press("ControlOrMeta+Home")
        editor.page.keyboard.type("Zqx")
    else:
        editor.frame.evaluate(f"() => {{ {EDITS[kind]} }}")
    session = SESSIONS["0"]
    log = session.change_log.path
    deadline = time.monotonic() + 30
    while not (log.exists() and log.stat().st_size) and time.monotonic() < deadline:
        time.sleep(0.5)
    assert log.exists(), "the edit never reached the log"
    assert log.stat().st_size, "the edit never reached the log"
    time.sleep(1)
    for _ in range(2):  # a second save, of the file the first one wrote
        assert save_document(session, SaveRequest())["error"] == 0
        with zipfile.ZipFile(session.document) as z:
            after = z.read("content.xml").decode()
        assert "Zqx" in after
        for said in (
            "hyphenation-keep", "text-overline-style", "print-content", "caption-gap",
        ):  # fmt: skip
            assert said in after
        kept = BODIES[kind].replace(">kept<", ">k<")
        for e in re.findall(
            r"<(?:text:span|draw:custom-shape|table:table-cell)[^>]*>", kept
        ):
            assert all(a in after for a in re.findall(r'[\w:-]+="[^"]*"', e)), e
    assert before != after


DECK = repo_root() / "tests/b_integration/host/data/everything.pptx"


def slides(package: zipfile.ZipFile) -> list[bytes]:
    names = [n for n in package.namelist() if re.fullmatch(r"ppt/slides/\w+\.xml", n)]
    return [package.read(n) for n in names]


def test_an_edit_of_a_deck_is_all_that_changes(editor_with, tmp_path):
    """A letter in the third slide, which has animations, and a slide moved."""
    document = tmp_path / "deck.pptx"
    shutil.copyfile(DECK, document)
    editor = editor_with([], document)
    editor.frame.evaluate(
        "() => { const d = Asc.editor.WordControl.m_oLogicDocument;"
        " const s = d.Slides[2].cSld.spTree[0]; d.StartAction(0);"
        " s.getDocContent().Content[0].Content.find(r => r.AddText && r.Content.length"
        " > 2).AddText('Zqx', 1); d.Recalculate(); d.FinalizeAction(); d.UpdateUndoRedo();"
        " Asc.editor.WordControl.GoToPage(6); Asc.editor.DublicateSlide(); }"
    )
    session = SESSIONS["0"]
    log = session.change_log.path
    deadline = time.monotonic() + 30
    while not (log.exists() and log.stat().st_size) and time.monotonic() < deadline:
        time.sleep(0.5)
    assert log.exists(), "the edit never reached the log"
    assert log.stat().st_size, "the edit never reached the log"
    time.sleep(2)
    for _ in range(2):  # the second is of the file the first one wrote
        assert save_document(session, SaveRequest())["error"] == 0
        with zipfile.ZipFile(DECK) as old, zipfile.ZipFile(session.document) as new:
            before, after = slides(old), slides(new)
        assert len(after) == len(before) + 1
        (edited,) = [s for s in before if s not in after]
        (changed,) = [s for s in after if b"Zqx" in s]
        # What moves on it is as it was, by the shapes' own numbers.
        timing = re.compile(rb"<p:timing>.*</p:timing>", re.DOTALL)
        for which in (rb'spid="\d+"', rb'presetID="\d+"'):
            was, now = (
                re.findall(which, timing.findall(s)[0]) for s in (edited, changed)
            )
            assert was
            assert was == now
