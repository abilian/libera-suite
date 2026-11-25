#!/usr/bin/env python3
"""The pictures of the Fidelity gallery: the same pages by Word, and by Libera
Suite before and after a change.

    uv run python fidelity.py FOLDER

FOLDER holds word/, before/ and after/, each with `<id>.pdf` for the documents
below: Word's are what `lb fidelity references` made, and ours the corpus
converted with each engine, both with the same fonts. Writes
src/develop/fidelity/<id>-<which>.webp, beside the pages that show them and not
in assets/, which every edition gets a copy of. Needs poppler and ImageMagick.
"""

from __future__ import annotations

import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

OUT = Path(__file__).parent / "src" / "develop" / "fidelity"
WHICH = ("word", "before", "after")
DPI = 100
# Each document and the pages shown, all of them where none is named. Those of
# a document with several are side by side.
SHOWN: dict[str, tuple[int, ...]] = {
    "s06": (),
    "s01": (1,),
    "a10": (4,),
    "s08": (),
    "s07": (),
    "a08": (5, 6, 7),
    "s04": (1,),
    "s03": (1,),
    "a06": (5, 6),
    "t01": (1,),
    "s10": (1,),
    "a03": (1,),
}
MAX_WIDTH = 1800


def tool(name: str) -> str:
    found = shutil.which(name)
    if found is None:
        sys.exit(f"{name} is not installed")
    return found


def pages(pdf: Path, wanted: tuple[int, ...], into: Path) -> list[Path]:
    command = [tool("pdftoppm"), "-r", str(DPI), "-png", str(pdf), str(into / "p")]
    subprocess.run(command, check=True, stderr=subprocess.DEVNULL)
    drawn = sorted(into.glob("p-*.png"))
    return [p for n, p in enumerate(drawn, 1) if not wanted or n in wanted]


def main(folder: Path) -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    for name, wanted in SHOWN.items():
        for which in WHICH:
            with tempfile.TemporaryDirectory() as scratch:
                drawn = pages(folder / which / f"{name}.pdf", wanted, Path(scratch))
                assert drawn, (name, which)
                # A grey line round each page: a blank one is a page too.
                command = [tool("magick"), *map(str, drawn)]
                command += ["-bordercolor", "#bbb", "-border", "1"]
                command += ["-bordercolor", "white", "-border", "6", "+append"]
                command += ["-resize", f"{MAX_WIDTH}x>", "-quality", "80"]
                out = OUT / f"{name}-{which}.webp"
                subprocess.run([*command, str(out)], check=True)
                print(out.name, len(drawn), out.stat().st_size // 1024, "KB")


if __name__ == "__main__":
    main(Path(sys.argv[1]))
