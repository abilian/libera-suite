"""A package of Microsoft's, its parts and the links between them, and parts
taken from one into another with what they refer to."""

from __future__ import annotations

import io
import posixpath
import re
import shutil
import zipfile
from dataclasses import dataclass, field
from typing import TYPE_CHECKING
from xml.etree import ElementTree as ET
from xml.sax.saxutils import quoteattr

if TYPE_CHECKING:
    import pathlib

OFFICE = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"
RELS = "http://schemas.openxmlformats.org/package/2006/relationships"
TYPES = "http://schemas.openxmlformats.org/package/2006/content-types"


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

    def write(self, path: pathlib.Path | io.BytesIO) -> None:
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


def parse(data: bytes) -> ET.Element:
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


def rels_of(part: str) -> str:
    folder, name = posixpath.split(part)
    return posixpath.join(folder, "_rels", f"{name}.rels")


def links(parts: Package, part: str) -> list[Link]:
    if rels_of(part) not in parts:
        return []
    return [
        Link(
            e.get("Id", ""),
            e.get("Type", ""),
            e.get("Target", ""),
            e.get("TargetMode") == "External",
        )
        for e in parse(parts[rels_of(part)]).iter(f"{{{RELS}}}Relationship")
    ]


def target_of(part: str, link: Link) -> str:
    """The part a link names, from the part that holds it."""
    if link.target.startswith("/"):
        return posixpath.normpath(link.target).lstrip("/")
    return posixpath.normpath(posixpath.join(posixpath.dirname(part), link.target))


def content_types(parts: Package) -> dict[str, str]:
    """By part, "/ppt/presentation.xml", and by extension, "png"."""
    return {
        (e.get("PartName", "") or e.get("Extension", "")).lower(): e.get(
            "ContentType", ""
        )
        for e in parse(parts["[Content_Types].xml"])
    }


def content_type(types: dict[str, str], part: str) -> str:
    extension = posixpath.splitext(part)[1].lstrip(".").lower()
    return types.get(f"/{part.lower()}") or types.get(extension, "")


def insert_before(data: bytes, end: str, text: str) -> bytes:
    """`text` before the last `end`, a closing tag whatever its prefix."""
    found = list(re.finditer(rf"</(?:\w+:)?{end}\s*>", data.decode()))
    if not found:
        msg = f"no closing {end}"
        raise ValueError(msg)
    decoded, at = data.decode(), found[-1].start()
    return (decoded[:at] + text + decoded[at:]).encode()


@dataclass
class Carrier:
    old: Package
    new: Package
    # What each part carried is called in the new package.
    names: dict[str, str] = field(default_factory=dict)
    _types: dict[str, str] = field(init=False)

    def __post_init__(self) -> None:
        self._types = content_types(self.old)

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
        if kind := content_type(self._types, part):
            self.new["[Content_Types].xml"] = insert_before(
                self.new["[Content_Types].xml"],
                "Types",
                f"<Override PartName={quoteattr('/' + name)}"
                f" ContentType={quoteattr(kind)}/>",
            )
        for link in links(self.old, part):
            self.link(name, link, self.brought(part, link))
        return name

    def brought(self, part: str, link: Link) -> str:
        if link.external:
            return link.target
        target = target_of(part, link)
        if target not in self.old:
            return link.target
        here = posixpath.dirname(self.names[part]) or "."
        return posixpath.relpath(self.carry(target), here)

    def link(self, part: str, link: Link, target: str, as_id: str = "") -> None:
        """A relationship of `part` like `link`, to `target`."""
        rels = rels_of(part)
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
        self.new[rels] = insert_before(existing, "Relationships", relationship)


def drop(parts: Package, names: set[str]) -> None:
    """The parts that nothing refers to any more, and what only they did."""
    while names:
        used = {
            target_of(of, link)
            for rels in parts.there
            if rels.endswith(".rels")
            for of in [
                posixpath.normpath(
                    f"{posixpath.dirname(rels)}/../{posixpath.basename(rels)[:-5]}"
                )
            ]
            for link in links(parts, "" if rels == "_rels/.rels" else of)
            if not link.external
        }
        unused = {name for name in names if name in parts and name not in used}
        names = {
            target_of(name, link)
            for name in unused
            for link in links(parts, name)
            if not link.external
        }
        types = parts["[Content_Types].xml"].decode()
        for name in unused:
            types = re.sub(
                rf'<Override [^>]*PartName="/{re.escape(name)}"[^>]*/>', "", types
            )
            parts.remove(name)
            if rels_of(name) in parts:
                parts.remove(rels_of(name))
        if unused:
            parts["[Content_Types].xml"] = types.encode()


MASTERS = re.compile(r"ppt/(?:slide|notes|handout)Masters/[^/]+\.xml")


def own_themes(path: pathlib.Path) -> None:
    """Give each master of a deck a theme of its own: PowerPoint opens none in
    which two share one, as those of PptxGenJS do until they are saved."""
    with zipfile.ZipFile(path) as archive:
        parts = Package(archive)
        carrier, seen = Carrier(parts, parts), set()
        for master in sorted(filter(MASTERS.fullmatch, parts.there)):
            for link in links(parts, master):
                theme = target_of(master, link)
                if link.kind != "theme" or theme not in parts:
                    continue
                if theme in seen:
                    carrier.names.clear()
                    own = posixpath.relpath(
                        carrier.carry(theme), posixpath.dirname(master)
                    )
                    rels = parts[rels_of(master)].decode()
                    parts[rels_of(master)] = rels.replace(
                        quoteattr(link.target), quoteattr(own)
                    ).encode()
                seen.add(theme)
        if not parts.changed:
            return
        whole = io.BytesIO()
        parts.write(whole)
    path.write_bytes(whole.getvalue())


def main_part(parts: Package) -> str:
    """The document's own part, "" if it has none or is of another dialect:
    ISO's strict one has other namespaces, which x2t does not write."""
    for link in links(parts, ""):
        if link.type == f"{OFFICE}/officeDocument":
            return target_of("", link)
    return ""


def spaces_in(*every: bytes) -> list[tuple[str, str]]:
    """The prefixes that some parts declare, with their namespaces; each must be
    of one only, as it may be named in an attribute."""
    found: dict[str, str] = {}
    bare: set[str] = set()
    for data in every:
        for _, (prefix, uri) in ET.iterparse(io.BytesIO(data), ("start-ns",)):
            if not prefix:
                bare.add(uri)
            elif found.setdefault(prefix, uri) != uri:
                msg = f"the prefix {prefix} is of two namespaces"
                raise ValueError(msg)
    for uri in sorted(bare - {"", *found.values()}):
        found[f"bare{len(found)}"] = uri
    return list(found.items())
