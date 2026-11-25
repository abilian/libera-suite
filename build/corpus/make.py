# /// script
# requires-python = ">=3.12"
# dependencies = ["python-docx==1.2.0", "python-pptx==1.0.2", "xlsxwriter==3.2.9"]
# ///
"""Make the documents of the corpus, and the manifest that says what they are.

    uv run build/corpus/make.py [FOLDER]      the documents, by the manifest
    uv run build/corpus/make.py --manifest    the manifest again: after a change

Without FOLDER, the folder references.py and score.py read. Each is checked
against the manifest's sha256: the same documents everywhere, or an error.
"""

from __future__ import annotations

import csv
import hashlib
import io
import random
import re
import sys
import tempfile
import zipfile
from pathlib import Path

import design
import sheets
import shown
import slides
import word

HERE = Path(__file__).parent
MANIFEST = HERE / "manifest.csv"
OUT = Path.home() / ".cache" / "libera-fidelity" / "made"
SEED = "2026"
BUILDERS = {"docx": word.build, "pptx": slides.build, "xlsx": sheets.build}
COLUMNS = ("id", "kind", "set", "license", "choice", "sha256", "bytes")
THEN = (2026, 1, 1, 0, 0, 0)


def settled(path: Path) -> bytes:
    """The package with its dates set and nothing compressed another way: the
    same bytes whenever and wherever it is made. One it holds too."""
    with zipfile.ZipFile(path) as z:
        parts = {name: z.read(name) for name in z.namelist()}
    return packed(parts)


def packed(parts: dict[str, bytes]) -> bytes:
    out = io.BytesIO()
    with zipfile.ZipFile(out, "w", zipfile.ZIP_STORED) as z:
        for name in sorted(parts, key=lambda n: (n != "[Content_Types].xml", n)):
            data = parts[name]
            if name.endswith(".xlsx"):
                with zipfile.ZipFile(io.BytesIO(data)) as inner:
                    data = packed({n: inner.read(n) for n in inner.namelist()})
            elif name == "docProps/core.xml":
                data = re.sub(
                    rb"\d{4}-\d\d-\d\dT\d\d:\d\d:\d\dZ", b"2026-01-01T00:00:00Z", data
                )
            elif "/charts/chart" in name:
                # python-pptx numbers its axes below zero, which the schema has not.
                data = re.sub(rb'((?:axId|crossAx) val=")-', rb"\1", data)
            z.writestr(zipfile.ZipInfo(name, THEN), data)
    return out.getvalue()


def every() -> list[design.Planned]:
    return [
        d for kind in design.AXES for which in design.SETS
        for d in design.plan(kind, which, SEED)
    ]  # fmt: skip


def make(document: design.Planned) -> bytes:
    draw = random.Random(f"{SEED}/{document.id}")
    with tempfile.TemporaryDirectory() as folder:
        path = Path(folder) / f"{document.id}.{document.kind}"
        BUILDERS[document.kind](document.choice, draw, path)
        return settled(path)


def write_manifest() -> None:
    with MANIFEST.open("w", encoding="utf-8", newline="") as file:
        rows = csv.writer(file, lineterminator="\n")
        rows.writerow(COLUMNS)
        for d in every():
            data = make(d)
            if lacks := shown.missing(d.kind, d.choice, data):
                sys.exit(f"{d.id} has not what it says: {lacks}")
            said = " ".join(f"{a}={v.replace(' ', '_')}" for a, v in d.choice.items())
            digest = hashlib.sha256(data).hexdigest()
            rows.writerow([d.id, d.kind, d.set, "CC0-1.0", said, digest, len(data)])


def write_documents(folder: Path) -> None:
    folder.mkdir(parents=True, exist_ok=True)
    with MANIFEST.open(encoding="utf-8", newline="") as file:
        wanted = {r["id"]: r["sha256"] for r in csv.DictReader(file)}
    documents = every()
    if set(wanted) != {d.id for d in documents}:
        sys.exit("the manifest is of another plan: make it again")
    for d in documents:
        data = make(d)
        if hashlib.sha256(data).hexdigest() != wanted[d.id]:
            sys.exit(f"{d.id} is not the one of the manifest")
        (folder / f"{d.id}.{d.kind}").write_bytes(data)
    print(len(documents), "documents in", folder)


if __name__ == "__main__":
    if sys.argv[1:] == ["--manifest"]:
        write_manifest()
    else:
        write_documents(Path(sys.argv[1]) if sys.argv[1:] else OUT)
