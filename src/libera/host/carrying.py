"""What x2t does not read, carried over a save.

A save writes a package from the engine's model, so a part the converter never
reads is gone from it: the handout master, the fonts a document carries, its
sensitivity label. Those that hang off the document as a whole are taken here
from the file that is open, with what they refer to, and put in the one x2t has
written. Nothing the user can change in the editor is: it would come back.
What is lost of a part that is there is `definitions`.

Not the parts of one slide, whose place only the engine knows; not those that
are only a cache or a program's own history (the thumbnail, PowerPoint's
changes). And nothing into or out of an encrypted package, which is not a zip.
"""

from __future__ import annotations

import logging
import posixpath
import re
import zipfile
from collections import Counter
from typing import TYPE_CHECKING
from xml.etree import ElementTree as ET
from xml.sax.saxutils import quoteattr

from libera.host import convert, definitions
from libera.host.packages import (
    OFFICE,
    Carrier,
    Link,
    Package,
    drop,
    insert_before,
    links,
    main_part,
    parse,
    rels_of,
    target_of,
)

if TYPE_CHECKING:
    import pathlib
    from collections.abc import Iterator

logger = logging.getLogger(__name__)

P = "http://schemas.openxmlformats.org/presentationml/2006/main"
W = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"
X = "http://schemas.openxmlformats.org/spreadsheetml/2006/main"
CORE = "http://schemas.openxmlformats.org/package/2006/metadata/core-properties"

A = "http://schemas.openxmlformats.org/drawingml/2006/main"
for _prefix, _space in (("p", P), ("w", W), ("a", A), ("r", OFFICE), ("cp", CORE)):
    ET.register_namespace(_prefix, _space)

PRESENTATION = "ppt/presentation.xml"
WORKBOOK = "xl/workbook.xml"
FONT_TABLE = "word/fontTable.xml"
DOCUMENT = "word/document.xml"
CORE_PROPERTIES = "docProps/core.xml"

# By the last word of its type: what hangs off a part, "" being the package.
CARRIED = {
    "": {"classificationlabels", "webextensiontaskpanes"},
    PRESENTATION: {"authors", "handoutMaster", "font"},
    WORKBOOK: {"person"},
    FONT_TABLE: {"font"},
}


def _top(carrier: Carrier, part: str) -> Iterator[tuple[Link, str]]:
    """What hangs off `part` and x2t left out, carried: each link, and its
    id in the new package."""
    written = {link.kind for link in links(carrier.new, part)}
    used = {link.id for link in links(carrier.new, part)}
    for link in links(carrier.old, part):
        if link.kind not in CARRIED[part] or link.kind in written or link.external:
            continue
        target = target_of(part, link)
        if target not in carrier.old:
            continue
        at = next(i for n in range(1, 1 << 16) if (i := f"rIdKept{n}") not in used)
        used.add(at)
        here = posixpath.dirname(part) or "."
        carrier.link(part, link, posixpath.relpath(carrier.carry(target), here), at)
        yield link, at


def _with_ids(element: ET.Element, ids: dict[str, str]) -> str:
    """The element as text, its relationships' ids as they are now, and of it
    only what the part's own namespaces hold: an unknown one must be declared
    ignorable, and is not here."""
    own = element.tag.split("}")[0]
    for e in element.iter():
        for name in list(e.attrib):
            if name == f"{{{OFFICE}}}id":
                e.set(name, ids[e.get(name, "")])
            elif name.startswith("{") and not name.startswith(own):
                del e.attrib[name]
        for child in list(e):
            if not child.tag.startswith((own, "{http://schemas.openxmlformats.org/")):
                e.remove(child)
    element.tail = None
    return ET.tostring(element, encoding="unicode")


def _all_there(element: ET.Element, ids: dict[str, str]) -> bool:
    return all(
        e.get(f"{{{OFFICE}}}id") in ids
        for e in element.iter()
        if e.get(f"{{{OFFICE}}}id") is not None
    )


def _presentation(carrier: Carrier) -> None:
    ids = {link.id: at for link, at in _top(carrier, PRESENTATION)}
    before = parse(carrier.old[PRESENTATION])
    for name, after in (
        ("handoutMasterIdLst", ("notesMasterIdLst", "sldMasterIdLst")),
        ("embeddedFontLst", ("smartTags", "notesSz")),
    ):
        element = before.find(f"{{{P}}}{name}")
        text = carrier.new[PRESENTATION].decode()
        if (
            element is None
            or f":{name}" in text
            or not len(element)
            or not _all_there(element, ids)
        ):
            continue
        for neighbour in after:
            pattern = rf"<p:{neighbour}\b(?:[^>]*/>|.*?</p:{neighbour}\s*>)"
            if found := re.search(pattern, text, re.DOTALL):
                end = found.end()
                text = text[:end] + _with_ids(element, ids) + text[end:]
                carrier.new[PRESENTATION] = text.encode()
                break


def _fonts(carrier: Carrier) -> None:
    """The font table's entries as they were: what a program without a font
    chooses another by, and the font itself if the document carries it."""
    ids = {link.id: at for link, at in _top(carrier, FONT_TABLE)}
    table = carrier.new[FONT_TABLE].decode()
    for font in parse(carrier.old[FONT_TABLE]).findall(f"{{{W}}}font"):
        if not _all_there(font, ids):
            continue
        name = quoteattr(font.get(f"{{{W}}}name", ""))
        text = _with_ids(font, ids)
        pattern = rf"<w:font w:name={re.escape(name)}\s*(?:/>|>.*?</w:font\s*>)"
        table, n = re.subn(pattern, text.replace("\\", r"\\"), table, flags=re.DOTALL)
        if not n:
            table = insert_before(table.encode(), "fonts", text).decode()
    carrier.new[FONT_TABLE] = table.encode()


def _last_printed(carrier: Carrier) -> None:
    printed = parse(carrier.old[CORE_PROPERTIES]).find(f"{{{CORE}}}lastPrinted")
    if printed is not None and b"lastPrinted" not in carrier.new[CORE_PROPERTIES]:
        printed.tail = None
        carrier.new[CORE_PROPERTIES] = insert_before(
            carrier.new[CORE_PROPERTIES],
            "coreProperties",
            ET.tostring(printed, encoding="unicode"),
        )


def _placeholders(carrier: Carrier) -> None:
    """The glossary, which the editor reads the placeholders of controls from,
    with the fonts and the settings it has; not if one was put in since."""
    parts = []
    for package in (carrier.old, carrier.new):
        found = [x for x in links(package, DOCUMENT) if x.kind == "glossaryDocument"]
        if len(found) != 1 or found[0].external:
            return
        parts.append((found[0], target_of(DOCUMENT, found[0])))
    (_, was), (link, now) = parts
    if was not in carrier.old or now not in carrier.new:
        return
    names = [
        {
            e.get(f"{{{W}}}val")
            for e in parse(data).iterfind(f".//{{{W}}}docPartPr/{{{W}}}name")
        }
        for data in (carrier.old[was], carrier.new[now])
    ]
    if not names[1] <= names[0]:
        return
    # Out of the way first, so that it has the name it had.
    rels = carrier.new[rels_of(DOCUMENT)].decode()
    carrier.new[rels_of(DOCUMENT)] = re.sub(
        rf'<Relationship\b[^>]*\bId="{re.escape(link.id)}"[^>]*?(?:/>|></Relationship>)',
        "",
        rels,
    ).encode()
    drop(carrier.new, {now})
    name = carrier.carry(was)
    carrier.link(DOCUMENT, link, posixpath.relpath(name, posixpath.dirname(DOCUMENT)))


# The kinds of chart that the editor writes as others, measured.
SIMPLER = {
    "bubbleChart": "scatterChart",
    "ofPieChart": "pieChart",
    "area3DChart": "areaChart",
    "line3DChart": "lineChart",
    "surface3DChart": "surfaceChart",
}


def _kinds(path: pathlib.Path) -> Counter[str]:
    found: Counter[str] = Counter()
    with zipfile.ZipFile(path) as package:
        for part in package.namelist():
            if re.fullmatch(r"(?:ppt|word|xl)/charts/chart\w*\.xml", part):
                said = package.read(part).decode(errors="replace")
                found.update(set(re.findall(r"<c:(\w+Chart)\b", said)))
    return found


def makes_charts_simpler(original: pathlib.Path, written: pathlib.Path) -> bool:
    """Whether a chart of `original` is one of a lesser kind in `written`: one
    that nobody has changed is as it was."""
    if not (zipfile.is_zipfile(original) and zipfile.is_zipfile(written)):
        return False
    was, now = _kinds(original), _kinds(written)
    return any(
        now[kind] < was[kind] and now[simpler] > was[simpler]
        for kind, simpler in SIMPLER.items()
    )


# What core writes into a chart nobody has changed: which part of the file it is.
KEPT = re.compile(rb"<!--libera:kept:(\d+)-(\d+):-->")


def identity_of(data: bytes) -> tuple[int, int]:
    """As core has it: the number of bytes, and their FNV-1a of 64 bits."""
    found = 14695981039346656037
    for byte in data:
        found = (found ^ byte) * 1099511628211 & 0xFFFFFFFFFFFFFFFF
    return len(data), found


def _unchanged(carrier: Carrier) -> None:
    """The charts that nobody has changed, as they were, with what hangs off
    each. The editor draws a bubble as a point and has no pie of a pie, and
    what it wrote of those was that."""
    old, new = carrier.old, carrier.new
    charts = {
        part: (int(kept[1]), int(kept[2]))
        for part in new.there
        if re.fullmatch(r"(?:ppt|word|xl)/charts/\w+\.xml", part)
        and (kept := KEPT.search(new[part][:500]))
    }
    if not charts:
        return
    sizes = {size for size, _ in charts.values()}
    parts = [p for p in old.there if "/charts/" in p and p.endswith(".xml")]
    known = {
        identity_of(old[p]): p
        for p in parts
        if old.archive.getinfo(p).file_size in sizes
    }
    sources = {
        part: known[identity] for part, identity in charts.items() if identity in known
    }
    dropped: set[str] = set()
    for part in sources:
        dropped |= {
            target_of(part, link) for link in links(new, part) if not link.external
        }
        if rels_of(part) in new:
            new.remove(rels_of(part))
    drop(new, dropped)
    for part, source in sources.items():
        new[part] = old[source]
        carrier.names[source] = part  # what it refers to is from there
        for link in links(old, source):
            carrier.link(part, link, carrier.brought(source, link))


STEPS = {
    PRESENTATION: _presentation,
    FONT_TABLE: _fonts,
    CORE_PROPERTIES: _last_printed,
}

# What only the part itself says, given back to it.
DEFINITIONS = {
    PRESENTATION: definitions.presentation_guides,
    "ppt/presProps.xml": definitions.slide_show,
    "ppt/tableStyles.xml": definitions.slide_table_styles,
    "word/settings.xml": definitions.settings,
    "word/styles.xml": definitions.word_styles,
    "xl/styles.xml": definitions.cell_styles,
}
THEME = re.compile(r"(?:ppt|word|xl)/theme/theme\d+\.xml")


def _sheets(parts: Package) -> dict[str, str]:
    """The sheets of a workbook, by name, and the parts they are."""
    if WORKBOOK not in parts:
        return {}
    named = {link.id: target_of(WORKBOOK, link) for link in links(parts, WORKBOOK)}
    found = {
        e.get("name", ""): named.get(e.get(f"{{{OFFICE}}}id", ""), "")
        for e in parse(parts[WORKBOOK]).iter(f"{{{X}}}sheet")
    }
    return {
        name: part
        for name, part in found.items()
        if part in parts and part.startswith("xl/worksheets/")
    }


def _tables(parts: Package) -> dict[str, str]:
    return {
        parse(parts[part]).get("displayName", ""): part
        for part in parts.there
        if re.fullmatch(r"xl/tables/\w+\.xml", part)
    }


def _definitions(carrier: Carrier) -> None:
    old, new = carrier.old, carrier.new
    changed = {
        part: put_back(parse(old[part]), new[part].decode())
        for part, put_back in DEFINITIONS.items()
        if part in old and part in new
    }
    before = {p: old[p] for p in sorted(filter(THEME.fullmatch, old.there))}
    now = {p: new[p] for p in sorted(filter(THEME.fullmatch, new.there))}
    themes = [parse(data) for data in before.values() if data not in now.values()]
    for part in [p for p, data in now.items() if data not in before.values()]:
        changed[part] = definitions.theme_fonts(
            themes, parse(new[part]), new[part].decode()
        )
    sheets = _sheets(old)
    for name, part in _sheets(new).items():
        if name in sheets:
            changed[part] = definitions.sheet(
                old[sheets[name]].decode(), new[part].decode()
            )
    if WORKBOOK in old and WORKBOOK in new:
        changed[WORKBOOK] = definitions.workbook(
            old[WORKBOOK].decode(), new[WORKBOOK].decode(), parse(old[WORKBOOK])
        )
        tables = _tables(old)
        for name, part in _tables(new).items():
            if name in tables:
                changed[part] = definitions.table(
                    old[tables[name]].decode(), new[part].decode()
                )
    for part, text in changed.items():
        if text.encode() != new[part]:
            parse(text.encode())  # what is not XML raises, and is not written
            new[part] = text.encode()


def _carry(old: Package, new: Package) -> None:
    if not main_part(old) or main_part(old) != main_part(new):
        return
    carrier = Carrier(old, new)
    for part in ("", WORKBOOK):
        if not part or (part in old and part in new):
            # Nothing names these but their relationship.
            list(_top(carrier, part))
    for part, step in STEPS.items():
        if part in old and part in new:
            step(carrier)
    _unchanged(carrier)
    if DOCUMENT in old and DOCUMENT in new:
        _placeholders(carrier)
    _definitions(carrier)


def _merge(original: pathlib.Path, written: pathlib.Path, out: pathlib.Path) -> None:
    """`written` with what `original` had besides, at `out`; no file there if
    it had nothing."""
    convert.check_package(original)
    with zipfile.ZipFile(original) as old, zipfile.ZipFile(written) as new:
        package = Package(new)
        _carry(Package(old), package)
        if package.changed:
            package.write(out)


# What a package this cannot read, or x2t's own if it changed, raises.
UNREADABLE = (
    convert.ConversionError,
    zipfile.BadZipFile,
    ET.ParseError,
    ValueError,
    KeyError,
)


def carry_over(original: pathlib.Path, written: pathlib.Path) -> None:
    """Put into `written`, the package x2t has just made, what it left out of
    `original`, the file that was open. The document is whole without it, so
    an original this cannot read leaves `written` as it is, and says so."""
    if not (zipfile.is_zipfile(original) and zipfile.is_zipfile(written)):
        return
    merged = written.with_name(f"{written.name}.carried")
    try:
        _merge(original, written, merged)
    except UNREADABLE as error:
        logger.warning("nothing carried over from %s: %s", original.name, error)
        merged.unlink(missing_ok=True)
        return
    if merged.exists():
        merged.replace(written)
