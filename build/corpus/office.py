"""The corpus Office writes itself (build/corpus/office/): what goes with it.

    uv run build/corpus/office.py pictures FOLDER
    uv run build/corpus/office.py manifest

`pictures`: the pictures the cards put in, the corpus's own, the same bytes
everywhere. `manifest`: office/manifest.csv, of the documents Office wrote, in
the cache: what each card shows, from its script, and its hash. Office's files
differ in their bytes from one run to the next: the manifest says which ones
the references were made of.
"""

from __future__ import annotations

import csv
import hashlib
import random
import re
import sys
from pathlib import Path

from images import picture

HERE = Path(__file__).parent / "office"
CACHE = Path.home() / ".cache" / "libera-fidelity" / "authored"
COLUMNS = ("id", "kind", "set", "license", "choice", "sha256", "bytes")
# A card in a script: "pc01" = @("what it shows", {
CARD = re.compile(r'^\s*"(\w+)" = @\("([^"]+)",', re.MULTILINE)


def pictures(folder: Path) -> None:
    out = folder / "pictures"
    out.mkdir(parents=True, exist_ok=True)
    for n in (1, 2):
        (out / f"hills{n}.png").write_bytes(picture(random.Random(n)).getvalue())


def row(id_: str, kind: str, set_: str, choice: str, license_: str = "cc0") -> dict:
    data = (CACHE / f"{id_}.{kind}").read_bytes()
    return {
        "id": id_, "kind": kind, "set": set_, "license": license_, "choice": choice,
        "sha256": hashlib.sha256(data).hexdigest(), "bytes": len(data),
    }  # fmt: skip


def three_sets(id_: str) -> str:
    """Documents of tiers 2 and 3, as the made corpus's: the first six looked
    at, two scored, the last two never looked at."""
    n = int(id_[2:])
    return "open" if n <= 6 else "check" if n <= 8 else "held"


def manifest() -> None:
    rows = []
    # The cards ask one question each: a set of their own.
    for script in sorted(HERE.glob("cards-*.ps1")):
        kind = script.stem.removeprefix("cards-")
        for id_, choice in CARD.findall(script.read_text(encoding="utf-8-sig")):
            rows.append(row(id_, kind, "cards", choice))
    # Word's real-life documents, designed in their script.
    script = HERE / "brochures-docx.ps1"
    for id_, choice in CARD.findall(script.read_text(encoding="utf-8-sig")):
        rows.append(row(id_, "docx", three_sets(id_), choice))
    # The consulting decks, written by decks.py and saved by PowerPoint.
    for document in sorted(CACHE.glob("pt*.pptx")):
        rows.append(
            row(
                document.stem,
                "pptx",
                three_sets(document.stem),
                "a consulting deck (decks.py)",
            )
        )
    # Documents from the templates Office for Windows installs (templates.ps1):
    # Microsoft's designs, in the cache and not in git, a set of their own, since
    # their fonts are Office's. templates.txt, beside them, names their template.
    names = CACHE / "templates.txt"
    if names.exists():
        for line in names.read_text(encoding="utf-8-sig").split("\n"):
            if line.strip():
                id_, template = line.strip().split("\t")
                kind = "docx" if id_.startswith("tw") else "pptx"
                rows.append(
                    row(
                        id_,
                        kind,
                        "templates",
                        f"Office's template {template}",
                        "microsoft-office",
                    )
                )
    with (HERE / "manifest.csv").open("w", encoding="utf-8", newline="") as out:
        writer = csv.DictWriter(out, COLUMNS, lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    print(len(rows), "documents")


if __name__ == "__main__":
    if sys.argv[1] == "pictures":
        pictures(Path(sys.argv[2]))
    else:
        manifest()
