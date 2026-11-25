"""What nobody edited of a file of Office's is as Office has it, after a save.

`everything.*` hold what our own documents do not: SmartArt, pivot tables,
slicers, animations, sound, threaded comments, tags. Office for Windows made
them (notes/experiments/fidelity-corpus/made_by_office.ps1).
"""

from __future__ import annotations

import re
import zipfile
from pathlib import Path

import pytest

from libera import payload
from libera.host import apps, carrying, convert, session

DATA = Path(__file__).parent / "data"
EDITORS = {"docx": apps.WORDS, "xlsx": apps.TABLES, "pptx": apps.SLIDES}


def saved(kind: str, work: Path) -> tuple[zipfile.ZipFile, zipfile.ZipFile]:
    """As an edited one is, with a change log of nothing."""
    document, editor = DATA / f"everything.{kind}", EDITORS[kind]
    made = session.Session(
        payload=payload.resolve().root, work=work, document=document, app=editor
    )
    session.configure(made)
    convert.convert_to_editor_bin(made, document)
    (made.doc / "changes").mkdir(exist_ok=True)
    (made.doc / "changes" / "changes0.json").write_text("[]", encoding="utf-8")
    out = work / f"out.{kind}"
    convert.export(made, out, editor.ids_by_ext[kind], None)
    carrying.carry_over(document, out)
    return zipfile.ZipFile(document), zipfile.ZipFile(out)


def parts(package: zipfile.ZipFile, pattern: str) -> list[bytes]:
    return sorted(package.read(n) for n in package.namelist() if re.search(pattern, n))


@pytest.mark.parametrize("kind", EDITORS)
def test_diagrams_are_drawn_as_they_were(kind, tmp_path):
    old, new = saved(kind, tmp_path)
    with old, new:
        for part in ("drawing", "layout", "quickStyle", "colors"):
            before = parts(old, rf"/diagrams/{part}\w*\.xml$")
            assert before
            assert parts(new, rf"/diagrams/{part}\w*\.xml$") == before


def test_a_deck_is_the_one_there_was(tmp_path):
    old, new = saved("pptx", tmp_path)
    with old, new:
        for part in ("slides/", "slideLayouts/", "theme/", "tags/", "media/"):
            pattern = rf"^ppt/{part}[^/]+$"
            # A save adds a master for notes, and its theme.
            assert set(parts(new, pattern)) >= set(parts(old, pattern)), part
        assert parts(new, r"^ppt/slides/[^/]+$") == parts(old, r"^ppt/slides/[^/]+$")
        assert parts(new, "modernComment") == parts(old, "modernComment")
        presentation = new.read("ppt/presentation.xml").decode()
        shows = re.findall(r'<p:custShow name="(\w+)"', presentation)
        assert shows == ["Short"]
        ids = re.findall(r"<p:custShow .*?</p:custShow>", presentation)[0]
        links = new.read("ppt/_rels/presentation.xml.rels").decode()
        for one in re.findall(r'r:id="(\w+)"', ids):
            assert re.search(rf'Id="{one}"[^>]*Target="slides/', links), one
        assert "<p:custDataLst" in presentation


def test_a_workbook_keeps_what_excel_says_of_it(tmp_path):
    old, new = saved("xlsx", tmp_path)
    with old, new:
        workbook = new.read("xl/workbook.xml").decode()
        assert "calcFeatures" in workbook
        assert "setVersion" in workbook
        names = [n for n in new.namelist() if "pivot" in n or "slicer" in n]
        assert len(names) >= 8


def test_the_glossary_of_a_document(tmp_path):
    old, new = saved("docx", tmp_path)
    with old, new:
        for part in ("document", "fontTable", "settings"):
            name = f"word/glossary/{part}.xml"
            assert new.read(name) == old.read(name)
