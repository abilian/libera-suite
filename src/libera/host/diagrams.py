"""The diagrams (SmartArt) of a document or a workbook, as they were.

A save draws one again, with other sizes; what it was drawn from is the same, so
one that nobody changed is the file's (`decks`, where the method is).
"""

from __future__ import annotations

import io
import posixpath
import re
import zipfile
from typing import TYPE_CHECKING

from libera.host.decks import DIAGRAM, Reading, pairs_of
from libera.host.packages import OFFICE, Carrier, Package, main_part, rels_of, target_of

if TYPE_CHECKING:
    from collections.abc import Iterator

    from libera.host.decks import Source

R = f"{{{OFFICE}}}"
OF_IT = ("dm", "lo", "qs", "cs")
RELATED = re.compile(rb'(<[\w:]*dataModelExt\b[^>]*\brelId=")([^"]*)"')


def has_some(opened: Source) -> bool:
    with zipfile.ZipFile(opened) as z:
        return any("/diagrams/data" in name for name in z.namelist())


def _holders(reading: Reading) -> list[str]:
    """The parts that may hold diagrams, in the document's order."""
    main = main_part(reading.parts)
    if not main.startswith("xl/"):
        return [main]
    sheets = [
        target_of(main, reading.links(main)[e.get(f"{R}id", "")])
        for e in reading.root(main).iter()
        if e.tag.endswith("}sheet")
    ]
    return [d for sheet in sheets for d in reading.of_kind(sheet, "drawing")]


def _diagrams(reading: Reading) -> Iterator[list[str]]:
    """The parts of each: what it says, how it is laid out, its style, its
    colours, and its drawing."""
    for part in _holders(reading):
        for e in reading.root(part).iter(DIAGRAM):
            links = reading.links(part)
            found = [target_of(part, links[e.get(f"{R}{x}", "")]) for x in OF_IT]
            drawn = RELATED.search(reading.parts[found[0]])
            name = drawn[2].decode() if drawn else ""
            found.append(target_of(part, links[name]) if name in links else "")
            yield found


def merge(original: Source, baseline: Source, saved: Source) -> bytes | None:
    """The save, with the diagrams nobody changed as the original has them."""
    with (
        zipfile.ZipFile(original) as o,
        zipfile.ZipFile(baseline) as b,
        zipfile.ZipFile(saved) as s,
    ):
        readings = [Reading(Package(z)) for z in (o, b, s)]
        if len({main_part(r.parts) for r in readings}) != 1:
            return None
        before, unedited, now = (list(_diagrams(r)) for r in readings)
        if len(before) != len(unedited):
            return None
        said = [
            ["".join(r.said(p) for p in parts if p) for parts in some]
            for r, some in ((readings[1], unedited), (readings[2], now))
        ]
        carrier = Carrier(readings[0].parts, readings[2].parts)
        parts = [part for some in now for part in some if part]
        for i, j in pairs_of(said[0], said[1], said[0], said[1]):
            own = all(before[i]) and all(now[j])
            # Two that share a part are not told apart.
            own = own and all(parts.count(part) == 1 for part in now[j])
            if own and said[0][i] == said[1][j]:
                _put(carrier, readings[0], before[i], now[j])
        out = io.BytesIO()
        readings[2].parts.write(out)
        return out.getvalue()


def _put(
    carrier: Carrier, original: Reading, before: list[str], now: list[str]
) -> None:
    new = carrier.new
    named = RELATED.search(new[now[0]])
    for part, at in zip(before, now, strict=True):
        data = original.parts[part]
        if at == now[0] and named is not None:
            # Its drawing is a link of the document, by the id it has there.
            data = RELATED.sub(rb"\g<1>" + named[2] + rb'"', data)
        if rels_of(at) in new:
            new.remove(rels_of(at))
        new[at] = data
        for link in original.links(part).values():
            goes = link.target
            if not link.external:
                here = posixpath.dirname(at)
                goes = posixpath.relpath(carrier.carry(target_of(part, link)), here)
            carrier.link(at, link, goes)
