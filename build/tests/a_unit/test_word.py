"""The fidelity references: what is kept, and when Word is left alone."""

from __future__ import annotations

import json
import subprocess
import zipfile
from pathlib import Path

import pytest
from libera_build import cli, word


@pytest.fixture
def document(tmp_path):
    made = tmp_path / "t01.docx"
    with zipfile.ZipFile(made, "w") as docx:
        docx.writestr(
            "word/document.xml",
            "<w:p><w:r><w:t>Frac</w:t></w:r><w:r><w:t xml:space='preserve'>tions "
            "simples</w:t></w:r></w:p><w:p ><w:r><w:t>Exercice</w:t></w:r></w:p>"
            "<w:p><w:r><w:delText>supprimé</w:delText></w:r></w:p>",
        )
    return made


@pytest.fixture
def driven(monkeypatch, tmp_path):
    """Word and osascript replaced: what the script answers, and the stops."""
    answers, stops = [], []
    monkeypatch.setattr(word, "FOLDER", tmp_path / "word")
    monkeypatch.setattr(word, "is_running", lambda: False)
    monkeypatch.setattr(word, "stop", lambda: stops.append(1))
    monkeypatch.setattr(word, "check", lambda *_: None)

    def run(command, **_):
        Path(command[4]).write_bytes(b"%PDF")  # the PDF the script was asked for
        return subprocess.CompletedProcess(command, *answers.pop(0))

    monkeypatch.setattr(word.subprocess, "run", run)
    return answers, stops


def test_references_has_a_parser_of_its_own():
    (call,) = cli.plan(["fidelity", "references", "t01"])
    assert call == cli.Call(word.main, (["t01"],))


def test_arabic_in_a_pdf_is_the_shapes_of_its_letters():
    shapes = "\u202b\u0627\ufedf\ufea3\u062f\ufbfe\ufed8\ufe94\u202c"
    assert word.words(shapes) == {"\u0627\u0644\u062d\u062f\u064a\u0642\u0629"}


def test_words_are_looked_for_in_the_pdf_deletions_aside(document):
    assert word.lost_words(document, "Fractions simples\nExercice 1") == 0
    assert word.lost_words(document, "") == 1


def test_a_pdf_word_never_wrote_is_a_failure(document, tmp_path):
    assert word.check(document, tmp_path / "t01.pdf") == "Word saved no PDF"


def test_references_are_kept_and_word_left_running(driven, document, tmp_path):
    """Word closes no document for a script: each stays open, and Word is stopped
    once, after the last."""
    answers, stops = driven
    answers.extend([(0, "1\n", ""), (0, "2\n", "")])
    word.export("t01", document, tmp_path / "t01.pdf", 1)
    word.export("t02", document, tmp_path / "t02.pdf", 2)
    assert (tmp_path / "t01.pdf").read_bytes() == b"%PDF"
    assert (tmp_path / "t02.pdf").read_bytes() == b"%PDF"
    assert stops == []


@pytest.mark.parametrize("answer", [(0, "2\n", ""), (1, "", "-128")])
def test_a_word_not_only_ours_is_left_alone(driven, document, tmp_path, answer):
    answers, stops = driven
    answers.append(answer)
    with pytest.raises(SystemExit):
        word.export("t01", document, tmp_path / "t01.pdf", 1)
    assert stops == []
    assert not (tmp_path / "t01.pdf").exists()


def test_an_open_word_is_refused(monkeypatch):
    monkeypatch.setattr(word, "is_running", lambda: True)
    with pytest.raises(SystemExit, match="Word is open"):
        word.start()


def test_references_of_two_words_are_not_mixed(tmp_path, monkeypatch):
    monkeypatch.setattr(word, "version", lambda: "16.115")
    (tmp_path / "SOURCE.json").write_text(json.dumps({"word_build": "16.114"}))
    with pytest.raises(SystemExit, match=r"made by Word 16\.114"):
        word.read_source(tmp_path)


def test_pdfs_of_unknown_origin_are_refused(tmp_path, monkeypatch):
    monkeypatch.setattr(word, "version", lambda: "16.115")
    (tmp_path / "t01.pdf").write_bytes(b"%PDF")
    with pytest.raises(SystemExit, match=r"no SOURCE\.json"):
        word.read_source(tmp_path)
