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


def manifest() -> None:
    rows = []
    for script in sorted(HERE.glob("cards-*.ps1")):
        kind = script.stem.removeprefix("cards-")
        for id_, choice in CARD.findall(script.read_text(encoding="utf-8")):
            data = (CACHE / f"{id_}.{kind}").read_bytes()
            rows.append({
                "id": id_, "kind": kind, "set": "open", "license": "cc0",
                "choice": choice, "sha256": hashlib.sha256(data).hexdigest(),
                "bytes": len(data),
            })  # fmt: skip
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
