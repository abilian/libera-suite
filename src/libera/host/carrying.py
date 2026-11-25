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
import shutil
import zipfile
from dataclasses import dataclass, field
from typing import TYPE_CHECKING
from xml.etree import ElementTree as ET
from xml.sax.saxutils import quoteattr

from libera.host import convert, definitions

if TYPE_CHECKING:
    import pathlib
    from collections.abc import Iterator

logger = logging.getLogger(__name__)

OFFICE = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"
RELS = "http://schemas.openxmlformats.org/package/2006/relationships"
TYPES = "http://schemas.openxmlformats.org/package/2006/content-types"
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
CORE_PROPERTIES = "docProps/core.xml"

# By the last word of its type: what hangs off a part, "" being the package.
CARRIED = {
    "": {"classificationlabels", "webextensiontaskpanes"},
    PRESENTATION: {"authors", "handoutMaster", "font"},
    WORKBOOK: {"person"},
    FONT_TABLE: {"font"},
}


class Package:
    """A package's parts, read when asked for, and those changed since."""

    def __init__(self, archive: zipfile.ZipFile) -> None:
        self.archive = archive
        self.there = set(archive.namelist())
        self.changed: dict[str, bytes] = {}
        self.gone: set[str] = set()

    def __contains__(self, part: str) -> bool:
        return part in self.there

    def __getitem__(self, part: str) -> bytes:
        if part in self.changed:
            return self.changed[part]
        return self.archive.read(part)

    def __setitem__(self, part: str, data: bytes) -> None:
        self.there.add(part)
        self.changed[part] = data

    def remove(self, part: str) -> None:
        self.there.discard(part)
        self.changed.pop(part, None)
        self.gone.add(part)

    def write(self, path: pathlib.Path) -> None:
        with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as out:
            for entry in self.archive.infolist():
                skipped = entry.filename in self.changed or entry.filename in self.gone
                if not (skipped or entry.is_dir()):
                    with (
                        self.archive.open(entry) as src,
                        out.open(entry, "w") as dst,
                    ):
                        shutil.copyfileobj(src, dst)
            for name, data in self.changed.items():
                out.writestr(name, data)


def _parse(data: bytes) -> ET.Element:
    """A part, as XML. No part of a package has a document type (ECMA-376,
    part 2), and what one declares can be made to unfold without end."""
    if b"<!DOCTYPE" in data.replace(b"\0", b""):
        msg = "a part declares a document type"
        raise ValueError(msg)
    return ET.fromstring(data)


@dataclass(frozen=True)
class Link:
    id: str
    type: str
    target: str
    external: bool

    @property
    def kind(self) -> str:
        return self.type.rsplit("/", 1)[-1]


def _rels_of(part: str) -> str:
    folder, name = posixpath.split(part)
    return posixpath.join(folder, "_rels", f"{name}.rels")


def _links(parts: Package, part: str) -> list[Link]:
    if _rels_of(part) not in parts:
        return []
    return [
        Link(
            e.get("Id", ""),
            e.get("Type", ""),
            e.get("Target", ""),
            e.get("TargetMode") == "External",
        )
        for e in _parse(parts[_rels_of(part)]).iter(f"{{{RELS}}}Relationship")
    ]


def _target(part: str, link: Link) -> str:
    """The part a link names, from the part that holds it."""
    if link.target.startswith("/"):
        return posixpath.normpath(link.target).lstrip("/")
    return posixpath.normpath(posixpath.join(posixpath.dirname(part), link.target))


def _content_type(parts: Package, part: str) -> str:
    root = _parse(parts["[Content_Types].xml"])
    for e in root.iter(f"{{{TYPES}}}Override"):
        if e.get("PartName", "").lstrip("/").lower() == part.lower():
            return e.get("ContentType", "")
    extension = posixpath.splitext(part)[1].lstrip(".").lower()
    for e in root.iter(f"{{{TYPES}}}Default"):
        if e.get("Extension", "").lower() == extension:
            return e.get("ContentType", "")
    return ""


def _insert_before(data: bytes, end: str, text: str) -> bytes:
    """`text` before the last `end`, a closing tag whatever its prefix."""
    found = list(re.finditer(rf"</(?:\w+:)?{end}\s*>", data.decode()))
    if not found:
        msg = f"no closing {end}"
        raise ValueError(msg)
    decoded, at = data.decode(), found[-1].start()
    return (decoded[:at] + text + decoded[at:]).encode()


@dataclass
class _Carrier:
    old: Package
    new: Package
    # What each part carried is called in the new package.
    names: dict[str, str] = field(default_factory=dict)

    def carry(self, part: str) -> str:
        """The part, and what it refers to, in the new package: its name there,
        another one where that is taken."""
        if part in self.names:
            return self.names[part]
        stem, extension = posixpath.splitext(part)
        name, n = part, 1
        taken = {existing.lower() for existing in self.new.there}
        while name.lower() in taken:
            n += 1
            name = f"{stem}_{n}{extension}"
        self.names[part] = name
        self.new[name] = self.old[part]
        if kind := _content_type(self.old, part):
            self.new["[Content_Types].xml"] = _insert_before(
                self.new["[Content_Types].xml"],
                "Types",
                f"<Override PartName={quoteattr('/' + name)}"
                f" ContentType={quoteattr(kind)}/>",
            )
        for link in _links(self.old, part):
            self.link(name, link, self.brought(part, link))
        return name

    def brought(self, part: str, link: Link) -> str:
        if link.external:
            return link.target
        target = _target(part, link)
        if target not in self.old:
            return link.target
        here = posixpath.dirname(self.names[part]) or "."
        return posixpath.relpath(self.carry(target), here)

    def link(self, part: str, link: Link, target: str, as_id: str = "") -> None:
        """A relationship of `part` like `link`, to `target`."""
        rels = _rels_of(part)
        mode = ' TargetMode="External"' if link.external else ""
        relationship = (
            f"<Relationship Id={quoteattr(as_id or link.id)}"
            f" Type={quoteattr(link.type)} Target={quoteattr(target)}{mode}/>"
        )
        if rels not in self.new:
            self.new[rels] = f'<Relationships xmlns="{RELS}"/>'.encode()
        existing = re.sub(
            rb"(<Relationships[^>]*)/>", rb"\1></Relationships>", self.new[rels]
        )
        self.new[rels] = _insert_before(existing, "Relationships", relationship)

    def top(self, part: str) -> Iterator[tuple[Link, str]]:
        """What hangs off `part` and x2t left out, carried: each link, and its
        id in the new package."""
        written = {link.kind for link in _links(self.new, part)}
        used = {link.id for link in _links(self.new, part)}
        for link in _links(self.old, part):
            if link.kind not in CARRIED[part] or link.kind in written or link.external:
                continue
            target = _target(part, link)
            if target not in self.old:
                continue
            at = next(i for n in range(1, 1 << 16) if (i := f"rIdKept{n}") not in used)
            used.add(at)
            here = posixpath.dirname(part) or "."
            self.link(part, link, posixpath.relpath(self.carry(target), here), at)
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


def _presentation(carrier: _Carrier) -> None:
    ids = {link.id: at for link, at in carrier.top(PRESENTATION)}
    before = _parse(carrier.old[PRESENTATION])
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


def _fonts(carrier: _Carrier) -> None:
    """The font table's entries as they were: what a program without a font
    chooses another by, and the font itself if the document carries it."""
    ids = {link.id: at for link, at in carrier.top(FONT_TABLE)}
    table = carrier.new[FONT_TABLE].decode()
    for font in _parse(carrier.old[FONT_TABLE]).findall(f"{{{W}}}font"):
        if not _all_there(font, ids):
            continue
        name = quoteattr(font.get(f"{{{W}}}name", ""))
        text = _with_ids(font, ids)
        pattern = rf"<w:font w:name={re.escape(name)}\s*(?:/>|>.*?</w:font\s*>)"
        table, n = re.subn(pattern, text.replace("\\", r"\\"), table, flags=re.DOTALL)
        if not n:
            table = _insert_before(table.encode(), "fonts", text).decode()
    carrier.new[FONT_TABLE] = table.encode()


def _last_printed(carrier: _Carrier) -> None:
    printed = _parse(carrier.old[CORE_PROPERTIES]).find(f"{{{CORE}}}lastPrinted")
    if printed is not None and b"lastPrinted" not in carrier.new[CORE_PROPERTIES]:
        printed.tail = None
        carrier.new[CORE_PROPERTIES] = _insert_before(
            carrier.new[CORE_PROPERTIES],
            "coreProperties",
            ET.tostring(printed, encoding="unicode"),
        )


# What core writes into a chart nobody has changed: which part of the file it is.
KEPT = re.compile(rb"<!--libera:kept:(\d+)-(\d+):-->")


def identity_of(data: bytes) -> tuple[int, int]:
    """As core has it: the number of bytes, and their FNV-1a of 64 bits."""
    found = 14695981039346656037
    for byte in data:
        found = (found ^ byte) * 1099511628211 & 0xFFFFFFFFFFFFFFFF
    return len(data), found


def _unchanged(carrier: _Carrier) -> None:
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
            _target(part, link) for link in _links(new, part) if not link.external
        }
        if _rels_of(part) in new:
            new.remove(_rels_of(part))
    _drop(new, dropped)
    for part, source in sources.items():
        new[part] = old[source]
        carrier.names[source] = part  # what it refers to is from there
        for link in _links(old, source):
            carrier.link(part, link, carrier.brought(source, link))


def _drop(parts: Package, names: set[str]) -> None:
    """The parts that nothing refers to any more, and what only they did."""
    while names:
        used = {
            _target(of, link)
            for rels in parts.there
            if rels.endswith(".rels")
            for of in [
                posixpath.normpath(
                    f"{posixpath.dirname(rels)}/../{posixpath.basename(rels)[:-5]}"
                )
            ]
            for link in _links(parts, "" if rels == "_rels/.rels" else of)
            if not link.external
        }
        unused = {name for name in names if name in parts and name not in used}
        names = {
            _target(name, link)
            for name in unused
            for link in _links(parts, name)
            if not link.external
        }
        types = parts["[Content_Types].xml"].decode()
        for name in unused:
            types = re.sub(
                rf'<Override [^>]*PartName="/{re.escape(name)}"[^>]*/>', "", types
            )
            parts.remove(name)
            if _rels_of(name) in parts:
                parts.remove(_rels_of(name))
        if unused:
            parts["[Content_Types].xml"] = types.encode()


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
    links = {link.id: _target(WORKBOOK, link) for link in _links(parts, WORKBOOK)}
    found = {
        e.get("name", ""): links.get(e.get(f"{{{OFFICE}}}id", ""), "")
        for e in _parse(parts[WORKBOOK]).iter(f"{{{X}}}sheet")
    }
    return {
        name: part
        for name, part in found.items()
        if part in parts and part.startswith("xl/worksheets/")
    }


def _tables(parts: Package) -> dict[str, str]:
    return {
        _parse(parts[part]).get("displayName", ""): part
        for part in parts.there
        if re.fullmatch(r"xl/tables/\w+\.xml", part)
    }


def _definitions(carrier: _Carrier) -> None:
    old, new = carrier.old, carrier.new
    changed = {
        part: put_back(_parse(old[part]), new[part].decode())
        for part, put_back in DEFINITIONS.items()
        if part in old and part in new
    }
    themes = [_parse(old[p]) for p in sorted(filter(THEME.fullmatch, old.there))]
    for part in sorted(filter(THEME.fullmatch, new.there)):
        changed[part] = definitions.theme_fonts(
            themes, _parse(new[part]), new[part].decode()
        )
    sheets = _sheets(old)
    for name, part in _sheets(new).items():
        if name in sheets:
            changed[part] = definitions.sheet(
                old[sheets[name]].decode(), new[part].decode()
            )
    if WORKBOOK in old and WORKBOOK in new:
        changed[WORKBOOK] = definitions.workbook(
            old[WORKBOOK].decode(), new[WORKBOOK].decode()
        )
        tables = _tables(old)
        for name, part in _tables(new).items():
            if name in tables:
                changed[part] = definitions.table(
                    old[tables[name]].decode(), new[part].decode()
                )
    for part, text in changed.items():
        if text.encode() != new[part]:
            _parse(text.encode())  # what is not XML raises, and is not written
            new[part] = text.encode()


def _main_part(parts: Package) -> str:
    """The document's own part, "" if it has none or is of another dialect:
    ISO's strict one has other namespaces, which x2t does not write."""
    for link in _links(parts, ""):
        if link.type == f"{OFFICE}/officeDocument":
            return _target("", link)
    return ""


def _carry(old: Package, new: Package) -> None:
    if not _main_part(old) or _main_part(old) != _main_part(new):
        return
    carrier = _Carrier(old, new)
    for part in ("", WORKBOOK):
        if not part or (part in old and part in new):
            # Nothing names these but their relationship.
            list(carrier.top(part))
    for part, step in STEPS.items():
        if part in old and part in new:
            step(carrier)
    _unchanged(carrier)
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
