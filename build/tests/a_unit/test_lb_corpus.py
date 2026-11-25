"""The plan of the documents made for the fidelity measure: build/corpus."""

from __future__ import annotations

import csv
import sys

import pytest
from libera_build.repo import REPO

CORPUS = REPO / "build" / "corpus"


@pytest.fixture
def design(monkeypatch):
    monkeypatch.syspath_prepend(str(CORPUS))
    import design

    yield design
    for name in ("design", "text"):
        sys.modules.pop(name, None)


KINDS = ("docx", "pptx", "xlsx")


@pytest.mark.parametrize("kind", KINDS)
def test_the_set_that_is_looked_at_has_every_value_and_most_pairs(design, kind):
    share, missing = design.coverage(design.plan(kind, "open", "2026"), kind)
    assert missing == []
    assert share > 0.65


@pytest.mark.parametrize("kind", KINDS)
def test_no_document_is_in_two_sets(design, kind):
    every = [
        tuple(d.choice.items())
        for which in design.SETS
        for d in design.plan(kind, which, "2026")
    ]
    assert len(every) == len(set(every)) == sum(design.SETS.values())


def test_a_font_has_the_letters_of_its_language(design):
    for d in design.plan("docx", "open", "2026"):
        if d.choice["language"] == "arabic":
            assert d.choice["font"] in {"Arial", "Times New Roman"}


def test_the_manifest_is_of_this_plan(design):
    with (CORPUS / "manifest.csv").open(encoding="utf-8", newline="") as file:
        written = {r["id"]: r for r in csv.DictReader(file)}
    planned = {
        d.id: " ".join(f"{a}={v.replace(' ', '_')}" for a, v in d.choice.items())
        for kind in KINDS
        for which in design.SETS
        for d in design.plan(kind, which, "2026")
    }
    assert {i: r["choice"] for i, r in written.items()} == planned
    assert {r["license"] for r in written.values()} == {"CC0-1.0"}
