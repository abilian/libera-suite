"""Which documents there are: each is a choice on every axis.

The axes are what people make and what the applications offer, and not what we
got wrong. A set is made one document at a time, each the candidate that shows
the most pairs of values no earlier one showed, so that a set of thirty is as
varied as thirty can be. The seed makes it, and nothing else.
"""

from __future__ import annotations

import itertools
import random
from typing import TYPE_CHECKING, NamedTuple

from text import LANGUAGES

if TYPE_CHECKING:
    from collections.abc import Iterable

FONTS = ("Arial", "Times New Roman", "Georgia", "Verdana", "Trebuchet MS")
# Which have the letters: the others would be replaced, by each side its own way.
LETTERS = {"arabic": ("Arial", "Times New Roman")}

AXES: dict[str, dict[str, tuple[str, ...]]] = {
    "docx": {
        "sort": (
            "letter",
            "report",
            "minutes",
            "cv",
            "invoice",
            "form",
            "newsletter",
            "worksheet",
            "timetable",
            "leaflet",
        ),
        "language": tuple(LANGUAGES),
        "font": FONTS,
        "paper": ("a4", "a4-landscape", "letter", "a5"),
        "columns": ("one", "two", "three"),
        "head": ("none", "numbered", "first-differs", "odd-even"),
        "list": ("none", "bullets", "numbers", "levels"),
        "table": ("none", "grid", "merged", "amounts", "long"),
        "picture": ("none", "inline", "left", "right", "box"),
        "text": ("left", "justified", "hyphenated"),
        "lines": ("single", "wide", "exact"),
        "detail": (
            "none",
            "link",
            "drop-cap",
            "leaders",
            "page-border",
            "characters",
            "footnotes",
            "shading",
        ),
    },
    "pptx": {
        "sort": ("lesson", "results", "project", "poster", "agenda", "portrait"),
        "language": tuple(LANGUAGES),
        "font": FONTS,
        "size": ("wide", "four-three", "a4"),
        "ground": ("plain", "dark", "gradient", "picture"),
        "list": ("none", "bullets", "levels", "numbers"),
        "table": ("none", "plain", "merged", "banded"),
        "chart": (
            "none",
            "column",
            "stacked",
            "bar",
            "line",
            "pie",
            "scatter",
            "doughnut",
        ),
        "shapes": ("none", "flow", "rotated", "group", "outline", "shadow"),
        "picture": ("none", "whole", "cropped"),
        "text": ("top", "middle", "columns", "upright", "spaced"),
        "extra": ("none", "notes", "link", "hidden-slide"),
    },
    "xlsx": {
        "sort": ("budget", "timetable", "invoice", "register", "marks", "stock"),
        "language": tuple(LANGUAGES),
        "font": FONTS,
        "paper": ("a4", "a4-landscape", "letter"),
        "fit": ("none", "one-wide", "scaled"),
        "numbers": ("plain", "thousands", "currency", "percent", "dates"),
        "formulas": ("sums", "conditions", "lookups", "other-sheet"),
        "cells": ("plain", "merged", "wrapped", "turned"),
        "lines": ("none", "thin", "mixed", "filled"),
        "chart": ("none", "column", "line", "pie"),
        "rule": ("none", "bar", "scale", "values"),
        "print": ("none", "titles", "area", "heads"),
        "view": ("none", "frozen", "filter", "hidden"),
    },
}
SETS = {"open": 30, "check": 15, "held": 15}
CANDIDATES = 60

Choice = dict[str, str]


class Planned(NamedTuple):
    id: str
    kind: str
    set: str
    choice: Choice


def pairs(choice: Choice) -> Iterable[frozenset[tuple[str, str]]]:
    return map(frozenset, itertools.combinations(choice.items(), 2))


def allowed(choice: Choice) -> bool:
    if choice.get("paper") == "a5" and choice["columns"] == "three":
        return False  # nobody does
    return choice["font"] in LETTERS.get(choice["language"], FONTS)


def plan(kind: str, which: str, seed: str) -> list[Planned]:
    axes = AXES[kind]
    draw = random.Random(f"{seed}/{kind}/{which}")
    seen: set[frozenset[tuple[str, str]]] = set()
    used: dict[tuple[str, str], int] = {}
    made: list[Planned] = []
    while len(made) < SETS[which]:
        drawn = (
            {axis: draw.choice(values) for axis, values in axes.items()}
            for _ in itertools.count()
        )
        candidates = list(itertools.islice(filter(allowed, drawn), CANDIDATES))

        def gain(choice: Choice) -> tuple[int, int]:
            new = sum(pair not in seen for pair in pairs(choice))
            return new, -sum(used.get(item, 0) for item in choice.items())

        best = max(candidates, key=gain)
        seen.update(pairs(best))
        for item in best.items():
            used[item] = used.get(item, 0) + 1
        name = f"{kind[0]}{which[0]}{len(made) + 1:02}"
        made.append(Planned(name, kind, which, best))
    return made


def coverage(documents: Iterable[Planned], kind: str) -> tuple[float, list[str]]:
    """The share of the pairs of values that some document has, and the values
    that none has."""
    documents = list(documents)
    axes = AXES[kind]
    possible = sum(len(a) * len(b) for a, b in itertools.combinations(axes.values(), 2))
    has = {pair for d in documents for pair in pairs(d.choice)}
    shown = {item for d in documents for item in d.choice.items()}
    missing = [
        f"{a}={v}" for a, values in axes.items() for v in values if (a, v) not in shown
    ]
    return len(has) / possible, missing
