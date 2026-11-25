"""An edit taken back, and a save: the document is as a save with no edit in it
leaves it. The change log is the editor's own, and is replayed as any is."""

from __future__ import annotations

import re
import shutil
import time
import zipfile
from typing import TYPE_CHECKING

import pytest
from support import probes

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
    assert save_document(session, SaveRequest())["error"] == 0

    now, then = contents(session.document), contents(unedited)
    assert set(now) == set(then)
    assert [part for part in now if now[part] != then[part]] == []
