"""A deck's save, with what was not edited as it was in the file.

Three decks, as `opendocument` has it: the file that was opened, what a save
makes of it with no edit, and the save. A slide, a layout, a master, a page of
notes or a theme that the last two have alike is the file's, with what hangs off
it; a slide they have otherwise is the file's too, but for the shapes that are.
What cannot be lined up is the save's, as it would have been.

Told alike but for what each save numbers again: the ids of shapes, those of
links, and the date in a field.
"""

from __future__ import annotations

import copy
import difflib
import hashlib
import io
import logging
import posixpath
import re
import zipfile
from dataclasses import dataclass, field
from typing import TYPE_CHECKING
from xml.sax.saxutils import escape, quoteattr

from libera.host.packages import (
    OFFICE,
    Carrier,
    Link,
    Package,
    drop,
    links,
    main_part,
    parse,
    rels_of,
    spaces_in,
    target_of,
)

if TYPE_CHECKING:
    import pathlib
    from collections.abc import Iterable, Iterator
    from xml.etree import ElementTree as ET

    Source = pathlib.Path | io.BytesIO

logger = logging.getLogger(__name__)

P = "{http://schemas.openxmlformats.org/presentationml/2006/main}"
A = "{http://schemas.openxmlformats.org/drawingml/2006/main}"
MC = "{http://schemas.openxmlformats.org/markup-compatibility/2006}"
R = f"{{{OFFICE}}}"
PRESENTATION = "ppt/presentation.xml"

# What a part hangs on rather than holds, and what the save has of its own.
STRUCTURE = {
    "slideLayout",
    "slideMaster",
    "notesSlide",
    "notesMaster",
    "handoutMaster",
    "theme",
    "slide",
    "presProps",
    "officeDocument",
}
# What can be changed beside the slide that has it.
BESIDE = {"comments"}
MODERN = "http://schemas.microsoft.com/office/2018/10/relationships/comments"
DIAGRAM = "{http://schemas.openxmlformats.org/drawingml/2006/diagram}relIds"
KINDS = re.compile(
    r"ppt/(?:slides|slideLayouts|slideMasters|notesSlides|notesMasters)/"
)
MADE_ANEW = {"creationId"}  # a number at random, at each save
ORDER = ["clrMapOvr", "transition", "timing", "hf", "extLst"]


def _local(tag: str) -> str:
    return tag.rpartition("}")[2]


def _numbered(root: ET.Element) -> dict[str, str]:
    """The shapes' ids, by their order."""
    ids = [e.get("id", "") for e in root.iter() if _local(e.tag) == "cNvPr"]
    return {name: f"#{i}" for i, name in reversed(list(enumerate(ids)))}


def _is_reference(tag: str, name: str) -> bool:
    """To a shape, by its id."""
    return name == "spid" or (name == "id" and tag in {"stCxn", "endCxn", "cNvPr"})


class Reading:
    """A package, and what its parts say, whatever they are called."""

    def __init__(self, parts: Package) -> None:
        self.parts = parts
        self._said: dict[str, str] = {}
        self._roots: dict[str, ET.Element] = {}
        self._linked: dict[str, dict[str, Link]] = {}
        self._known: dict[str, str] = {}

    def know(self, slides: dict[str, str]) -> None:
        """Which slides these are, for what jumps to one."""
        self._known = slides
        self._said = {p: s for p, s in self._said.items() if "/slides/" not in p}

    def names(self, part: str) -> str:
        """Of its shapes, which an edit of one leaves."""
        return "\n".join(
            e.get("name", "")
            for e in self.root(part).iter()
            if _local(e.tag) == "cNvPr"
        )

    def root(self, part: str) -> ET.Element:
        if part not in self._roots:
            self._roots[part] = parse(self.parts[part])
        return self._roots[part]

    def links(self, part: str) -> dict[str, Link]:
        if part not in self._linked:
            self._linked[part] = {link.id: link for link in links(self.parts, part)}
        return self._linked[part]

    def of_kind(self, part: str, kind: str) -> list[str]:
        return [
            target_of(part, link)
            for link in self.links(part).values()
            if link.kind == kind and not link.external
        ]

    def listed(self, part: str, name: str) -> list[str]:
        """The parts an element of `part` lists, in its order."""
        there = self.root(part).find(f"{P}{name}")
        return [
            target_of(part, self.links(part)[e.get(f"{R}id", "")])
            for e in (() if there is None else there)
        ]

    def said(self, part: str) -> str:
        """What a part says, as a digest."""
        if part not in self._said:
            data = self.parts[part]
            if part.endswith(".xml"):
                root = self.root(part)
                data = self.canon(part, root, _numbered(root)).encode()
            elif "/embeddings/" in part and zipfile.is_zipfile(io.BytesIO(data)):
                # Written at each save from an old file, at another time.
                with zipfile.ZipFile(io.BytesIO(data)) as z:
                    data = repr(
                        sorted((i.filename, i.CRC) for i in z.infolist())
                    ).encode()
            self._said[part] = hashlib.sha256(data).hexdigest()
        return self._said[part]

    def linked(self, part: str, name: str) -> str:
        """What is at the end of a link."""
        link = self.links(part).get(name)
        if link is None:
            return ""
        if link.external:
            return f"{link.kind} {link.target}"
        target = target_of(part, link)
        if link.kind == "slide":
            return f"slide {self._known.get(target, target) if self._known else ''}"
        if link.kind in STRUCTURE:
            return link.kind
        return f"{link.kind} {self.said(target) if target in self.parts else ''}"

    def canon(self, part: str, e: ET.Element, ids: dict[str, str]) -> str:
        tag = _local(e.tag)
        if tag in MADE_ANEW:
            return ""
        said = [e.tag]
        for name, value in sorted(e.attrib.items()):
            if name.startswith(R):
                said.append(f"{name}={self.linked(part, value)}")
            elif _is_reference(tag, name):
                said.append(f"{name}={ids.get(value, value)}")
            elif tag == "dataModelExt" and name == "relId":
                pass  # a link of what holds the diagram
            else:
                said.append(f"{name}={value}")
        of_now = tag == "fld" and e.get("type", "").startswith("datetime")
        for child in e:
            if not (of_now and _local(child.tag) == "t"):
                said.append(self.canon(part, child, ids))
        if tag != "sldLayoutIdLst":
            said.append((e.text or "") if len(e) == 0 else (e.text or "").strip())
            return f"<{chr(1).join(said)}>"
        return ""


@dataclass
class Merger:
    original: Reading
    baseline: Reading
    saved: Reading
    carrier: Carrier
    # The parts of the original, and what they are in the save.
    places: dict[str, str] = field(default_factory=dict)
    dropped: set[str] = field(default_factory=set)
    # Parts of the save with nothing under them, by what they say.
    _leaves: dict[tuple[str, bytes], str] = field(default_factory=dict)

    def merge(self) -> None:
        for part in self.saved.parts.there:
            if "/media/" in part and rels_of(part) not in self.saved.parts:
                self._leaves[self._leaf(self.saved.parts[part], part)] = part
        pairs = list(self._pairs())
        self.places = {o: s for o, _, s in pairs}
        for deck, which in ((self.baseline, 1), (self.saved, 2)):
            deck.know({three[which]: three[0] for three in pairs})
        for three in pairs:
            self._keep(*three)
        self._of_the_deck()
        # And what was carried for a part that was then left.
        drop(self.saved.parts, {*self.dropped, *self.carrier.names.values()})

    def _keep(self, o: str, b: str, s: str) -> None:
        try:
            if self.baseline.said(b) == self.saved.said(s):
                self._put(o, b, s, self.original.parts[o])
            elif "/slides/" in s:
                self._put(o, b, s, *_Slide(self, o, b, s).merge())
        except UNALIKE as error:
            logger.info("%s is as the editor has it: %s", s, error)

    def _of_the_deck(self) -> None:
        """Its shows, of some of its slides, and what an add-in says of it."""
        old, new = self.original, self.saved.parts
        text = new[PRESENTATION].decode()
        ids = {
            target_of(PRESENTATION, link): link.id
            for link in self.saved.links(PRESENTATION).values()
        }
        put = ""
        for name in ("custShowLst", "custDataLst"):
            e = old.root(PRESENTATION).find(f"{P}{name}")
            if e is None or f"<p:{name}" in text:
                continue
            e = copy.deepcopy(e)
            for holder in list(e.iter()):
                for child in list(holder):
                    if (named := child.get(f"{R}id")) is None:
                        continue
                    link = old.links(PRESENTATION)[named]
                    target = target_of(PRESENTATION, link)
                    if name == "custDataLst":
                        child.set(f"{R}id", f"rIdKept{named}")
                        goes = posixpath.relpath(self.carrier.carry(target), "ppt")
                        self.carrier.link(PRESENTATION, link, goes, f"rIdKept{named}")
                    elif self.places.get(target) in ids:
                        child.set(f"{R}id", ids[self.places[target]])
                    else:  # a slide that was deleted
                        holder.remove(child)
            spaces = spaces_in(old.parts[PRESENTATION])
            put += write(e, spaces).decode().partition("\n")[2]
        # In the schema's order, after these.
        after = re.search(r"<p:notesSz\b[^>]*?(?:/>|></p:notesSz\s*>)", text)
        fonts = re.search(r"</p:embeddedFontLst\s*>", text)
        if put and (at := fonts or after) is not None:
            new[PRESENTATION] = (text[: at.end()] + put + text[at.end() :]).encode()

    @staticmethod
    def _leaf(data: bytes, part: str) -> tuple[str, bytes]:
        return posixpath.splitext(part)[1].lower(), hashlib.sha256(data).digest()

    def _pairs(self) -> Iterator[tuple[str, str, str]]:
        """Each part of the original, what a save makes of it, and what it is
        in the save."""
        yield from self._listed(PRESENTATION, "sldIdLst", ("notesSlide",))
        for o, b, s in list(self._listed(PRESENTATION, "sldMasterIdLst", ("theme",))):
            yield o, b, s
            if "/slideMasters/" in s:
                yield from self._lined_up(
                    self.original.listed(o, "sldLayoutIdLst"),
                    self.baseline.listed(b, "sldLayoutIdLst"),
                    self.saved.listed(s, "sldLayoutIdLst"),
                )
        yield from self._listed(PRESENTATION, "notesMasterIdLst", ("theme",))

    def _listed(
        self, part: str, name: str, beside: Iterable[str]
    ) -> Iterator[tuple[str, str, str]]:
        decks = (self.original, self.baseline, self.saved)
        every = [deck.listed(part, name) for deck in decks]
        for three in self._lined_up(*every):
            yield three
            for kind in beside:
                found = [
                    deck.of_kind(p, kind) for deck, p in zip(decks, three, strict=True)
                ]
                if all(len(f) == 1 for f in found):
                    yield found[0][0], found[1][0], found[2][0]

    def _lined_up(
        self, o: list[str], b: list[str], s: list[str]
    ) -> Iterator[tuple[str, str, str]]:
        if len(o) != len(b):
            logger.info("%d parts are %d after a save", len(o), len(b))
            return
        said_b = [self.baseline.said(p) for p in b]
        said_s = [self.saved.said(p) for p in s]
        names = [self.baseline.names(p) for p in b], [self.saved.names(p) for p in s]
        for i, j in pairs_of(said_b, said_s, *names):
            yield o[i], b[i], s[j]

    def _put(
        self, o: str, b: str, s: str, data: bytes, more: Iterable[Link] = ()
    ) -> None:
        """What is in the original at `o` at the place `s` of the save."""
        self._check(o, set())
        new: list[tuple[Link, str]] = [(link, link.target) for link in more]
        # An id may be named, by an attribute, or not: a layout, a slide's notes.
        was, now = (
            set(re.findall(r'"([^"<>&\s]+)"', x.decode()))
            for x in (self.original.parts[o], data)
        )
        for link in self.original.links(o).values():
            named = link.id in now or (link.id not in was and link.kind != "slide")
            target = self._target(o, b, s, link, named)
            if target is not None:
                new.append((link, target))
        known = {link.kind for link in self.original.links(o).values()}
        ids = {link.id for link, _ in new}
        for link in self.saved.links(s).values():
            if link.kind in known:
                continue
            if link.kind in BESIDE or self._is_new(b, s, link):
                as_id = next(
                    n for i in range(1, 1 << 16) if (n := f"rIdNew{i}") not in ids
                )
                ids.add(as_id)
                new.append((
                    Link(as_id, link.type, link.target, link.external),
                    link.target,
                ))
        data = self._layouts_of(s, data, new)
        self.dropped |= {
            target_of(s, link)
            for link in self.saved.links(s).values()
            if not link.external and link.kind not in STRUCTURE - {"notesSlide"}
        }
        if rels_of(s) in self.saved.parts:
            self.saved.parts.remove(rels_of(s))
        self.saved.parts[s] = data
        for link, target in new:
            self.carrier.link(s, link, target)

    def _same_beside(self, b: str, s: str, kind: str) -> bool:
        was, now = (
            [deck.said(p) for p in deck.of_kind(part, kind)]
            for deck, part in ((self.baseline, b), (self.saved, s))
        )
        return was == now

    def _is_new(self, b: str, s: str, link: Link) -> bool:
        """Whether these are notes someone wrote: a save gives an empty page of
        them to each slide that has none."""
        if link.kind != "notesSlide":
            return False
        was = [self.baseline.said(p) for p in self.baseline.of_kind(b, link.kind)]
        return self.saved.said(target_of(s, link)) not in was

    def _check(self, part: str, seen: set[str]) -> None:
        """That nothing under the part is the deck again."""
        for link in self.original.links(part).values():
            if link.external or (link.kind in STRUCTURE and not seen):
                continue
            target = target_of(part, link)
            if link.kind in STRUCTURE or KINDS.match(target):
                msg = f"{part} holds {target}"
                raise ValueError(msg)
            if target not in seen and target in self.original.parts:
                self._check(target, seen | {part, target})

    def _target(self, o: str, b: str, s: str, link: Link, named: bool) -> str | None:
        """Where a link of the original goes in the save, None for nowhere;
        `named` if the original names it, and what it now says does too."""
        here = posixpath.dirname(s)
        if link.external:
            return link.target
        target = target_of(o, link)
        if link.kind == "slide" and "/slides/" in o:
            goes = self.places[target] if named else None
        elif link.type == MODERN and self._same_beside(b, s, link.kind):
            goes = self.carrier.carry(target)
        elif link.kind in STRUCTURE | BESIDE and self.saved.of_kind(s, link.kind):
            goes = self.saved.of_kind(s, link.kind)[0]
        elif (
            link.kind in STRUCTURE
            or (link.kind in BESIDE and self.baseline.of_kind(b, link.kind))
            or not named
            or target not in self.original.parts
        ):
            goes = None
        else:
            leaf = self._leaves.get(self._leaf(self.original.parts[target], target))
            goes = leaf or self.carrier.carry(target)
            self.carrier.names[target] = goes
        return None if goes is None else posixpath.relpath(goes, here)

    def _layouts_of(self, s: str, data: bytes, new: list[tuple[Link, str]]) -> bytes:
        """A master with the layouts of the save, which numbers them."""
        pattern = rb"<p:sldLayoutIdLst\b.*?</p:sldLayoutIdLst\s*>"
        theirs = re.search(pattern, self.saved.parts[s], re.DOTALL)
        if "/slideMasters/" not in s or theirs is None:
            return data
        new[:] = [(link, t) for link, t in new if link.kind != "slideLayout"]
        listed = theirs[0].decode()
        for i, link in enumerate(
            link for link in self.saved.links(s).values() if link.kind == "slideLayout"
        ):
            as_id = f"rIdLayout{i}"
            listed = listed.replace(f'"{link.id}"', f'"{as_id}"')
            new.append((
                Link(as_id, link.type, link.target, external=False),
                link.target,
            ))
        made, n = re.subn(
            pattern, lambda _: listed.encode(), data, count=1, flags=re.DOTALL
        )
        if n != 1:
            msg = f"{s} lists its layouts in another way"
            raise ValueError(msg)
        return made


def pairs_of(
    b: list[str], s: list[str], names_b: list[str], names_s: list[str]
) -> list[tuple[int, int]]:
    """The places in `b` and in `s` of the same things: those that say the same,
    moved or not, then those of one name, then those between the same ones."""
    matcher = difflib.SequenceMatcher(None, b, s, autojunk=False)
    blocks = matcher.get_opcodes()
    left_b, left_s = dict.fromkeys(range(len(b))), dict.fromkeys(range(len(s)))
    found: list[tuple[int, int]] = []

    def pair(i: int, j: int) -> None:
        if i in left_b and j in left_s:
            del left_b[i], left_s[j]
            found.append((i, j))

    for block in matcher.get_matching_blocks():
        for n in range(block.size):
            pair(block.a + n, block.b + n)
    for said_b, said_s in ((b, s), (names_b, names_s)):
        for j in list(left_s):
            pair(
                next((i for i in left_b if said_s[j] and said_b[i] == said_s[j]), -1), j
            )
    for _, b1, b2, s1, s2 in blocks:
        of_b = [i for i in range(b1, b2) if i in left_b]
        of_s = [j for j in range(s1, s2) if j in left_s]
        if len(of_b) == len(of_s):
            for i, j in zip(of_b, of_s, strict=True):
                pair(i, j)
    return found


def _name(shape: ET.Element) -> str | None:
    named = next((e for e in shape.iter() if _local(e.tag) == "cNvPr"), None)
    return None if named is None else named.get("name")


def _slot(e: ET.Element) -> str:
    """What of a slide this is, an alternative being what it is one of."""
    if e.tag == f"{MC}AlternateContent":
        for choice in e:
            for child in choice:
                return _local(child.tag)
    return _local(e.tag)


def _new_ids(
    made: ET.Element,
    paired: dict[int, int],
    kept: dict[int, int],
    o: list[ET.Element],
    s: list[ET.Element],
) -> dict[str, str]:
    """The ids of the save's shapes, as they are among the original's."""

    def ids_in(e: ET.Element) -> list[str]:
        return [c.get("id", "") for c in e.iter() if _local(c.tag) == "cNvPr"]

    found: dict[str, str] = {}
    for j, i in paired.items():
        mine, theirs = ids_in(o[i]), ids_in(s[j])
        if len(mine) == len(theirs):
            found |= dict(zip(theirs, mine, strict=True))
        elif mine and theirs:
            found[theirs[0]] = mine[0]
    used = [int(x) for x in ids_in(made) if x.isdigit()]
    free = max([1, *used]) + 1
    for j, e in enumerate(s):
        for name in ids_in(e) if j not in kept else ():
            if name not in found:
                found[name] = str(free)
                free += 1
    return found


class _Slide:
    """A slide that was edited: the original's, but for what was."""

    def __init__(self, merger: Merger, o: str, b: str, s: str) -> None:
        self.decks = (merger.original, merger.baseline, merger.saved)
        self.parts = (o, b, s)
        self.roots = [d.root(p) for d, p in zip(self.decks, self.parts, strict=True)]
        self.ids = [_numbered(root) for root in self.roots]
        self.merger = merger

    def _said(self, which: int, e: ET.Element) -> str:
        return self.decks[which].canon(self.parts[which], e, self.ids[which])

    def _shape(self, which: int, e: ET.Element) -> str:
        """With what it refers to by name: deleting one numbers the others."""
        names = {
            c.get("id", ""): c.get("name", "")
            for c in self.roots[which].iter()
            if _local(c.tag) == "cNvPr"
        }
        return self.decks[which].canon(self.parts[which], e, names)

    def _tree(self, which: int) -> ET.Element:
        tree = self.roots[which].find(f"{P}cSld/{P}spTree")
        if tree is None:
            msg = "a slide with no shapes"
            raise ValueError(msg)
        return tree

    def _shapes(self, which: int) -> list[ET.Element]:
        head = {f"{P}nvGrpSpPr", f"{P}grpSpPr", f"{P}extLst"}
        return [e for e in self._tree(which) if e.tag not in head]

    def merge(self) -> tuple[bytes, list[Link]]:
        o, b, s = (self._shapes(i) for i in range(3))
        if [*map(_name, o)] != [*map(_name, b)]:
            msg = "its shapes are others after a save"
            raise ValueError(msg)
        said_b = [self._shape(1, e) for e in b]
        said_s = [self._shape(2, e) for e in s]
        names = ([_name(e) or "" for e in some] for some in (b, s))
        paired = {j: i for i, j in pairs_of(said_b, said_s, *names)}
        kept = {j: i for j, i in paired.items() if said_b[i] == said_s[j]}
        spaces = spaces_in(*(d.parts[p] for d, p in self._two()))
        made = copy.deepcopy(self.roots[0])
        ids = _new_ids(made, paired, kept, o, s)
        more: dict[str, Link] = {}
        shapes = [
            copy.deepcopy(o[kept[j]]) if j in kept else self._taken(e, ids, more)
            for j, e in enumerate(s)
        ]
        self._fill(made, shapes, ids, more)
        return write(made, spaces), list(more.values())

    def _two(self) -> Iterator[tuple[Reading, str]]:
        for which in (0, 2):
            yield self.decks[which], self.parts[which]

    def _taken(
        self, e: ET.Element, ids: dict[str, str], more: dict[str, Link]
    ) -> ET.Element:
        """An element of the save, with its ids and its links."""
        taken = copy.deepcopy(e)
        theirs = self.decks[2].links(self.parts[2])
        if taken.find(f".//{DIAGRAM}") is not None:
            msg = "a diagram that was edited, whose drawing has no link in it"
            raise ValueError(msg)
        for c in taken.iter():
            for name, value in c.attrib.items():
                if name.startswith(R) and value:
                    link = theirs[value]
                    more.setdefault(
                        value,
                        Link(f"rIdSaved{value}", link.type, link.target, link.external),
                    )
                    c.set(name, more[value].id)
                elif _is_reference(_local(c.tag), name):
                    c.set(name, ids.get(value, value))
        return taken

    def _fill(
        self,
        made: ET.Element,
        shapes: list[ET.Element],
        ids: dict[str, str],
        more: dict[str, Link],
    ) -> None:
        tree = made.find(f"{P}cSld/{P}spTree")
        if tree is None:
            msg = "a slide with no shapes"
            raise ValueError(msg)
        at = next(
            (i + 1 for i, e in enumerate(tree) if e.tag == f"{P}grpSpPr"), len(tree)
        )
        head = {f"{P}nvGrpSpPr", f"{P}grpSpPr", f"{P}extLst"}
        for e in [e for e in tree if e.tag not in head]:
            tree.remove(e)
        for i, e in enumerate(shapes):
            tree.insert(at + i, e)
        self._slots(made, ids, more)
        c_slide = made.find(f"{P}cSld")
        if c_slide is not None:
            self._background(c_slide, ids, more)
        for name in {*self.roots[1].attrib, *self.roots[2].attrib}:
            if self.roots[1].get(name) != self.roots[2].get(name):
                made.attrib.pop(name, None)
                if (value := self.roots[2].get(name)) is not None:
                    made.set(name, value)

    def _background(
        self, c_slide: ET.Element, ids: dict[str, str], more: dict[str, Link]
    ) -> None:
        was, now = (self.roots[i].find(f"{P}cSld/{P}bg") for i in (1, 2))
        said = ["" if e is None else self._said(i, e) for i, e in ((1, was), (2, now))]
        if said[0] == said[1]:
            return
        mine = c_slide.find(f"{P}bg")
        if mine is not None:
            c_slide.remove(mine)
        if now is not None:
            c_slide.insert(0, self._taken(now, ids, more))

    def _slots(
        self, made: ET.Element, ids: dict[str, str], more: dict[str, Link]
    ) -> None:
        """What is beside the shapes: how the slide comes, what moves on it."""

        def slots(root: ET.Element) -> dict[str, ET.Element]:
            return {_slot(e): e for e in root if e.tag != f"{P}cSld"}

        mine, was, now = slots(made), slots(self.roots[1]), slots(self.roots[2])
        for name in {*was, *now}:
            said = [
                "" if e is None else self._shape(i, e)
                for i, e in ((1, was.get(name)), (2, now.get(name)))
            ]
            if said[0] == said[1]:
                continue
            if name not in ORDER:
                msg = f"a slide with {name}"
                raise ValueError(msg)
            if name in mine:
                made.remove(mine.pop(name))
            if name in now:
                mine[name] = self._taken(now[name], ids, more)
        for e in mine.values():
            if e in list(made):
                made.remove(e)
        for name in sorted(mine, key=lambda n: ORDER.index(n) if n in ORDER else 0):
            made.append(mine[name])


def write(root: ET.Element, spaces: list[tuple[str, str]]) -> bytes:
    """With every prefix declared: what is for some programs only is told by
    one, in an attribute."""
    prefixes: dict[str, str] = {}
    for prefix, uri in spaces:
        prefixes.setdefault(uri, prefix)

    def name(tag: str) -> str:
        uri, _, local = tag[1:].rpartition("}") if tag[0] == "{" else ("", "", tag)
        if uri == "http://www.w3.org/XML/1998/namespace":
            return f"xml:{local}"
        return f"{prefixes[uri]}:{local}" if uri else local

    def put(e: ET.Element, declared: str) -> Iterator[str]:
        tag = name(e.tag)
        said = "".join(f" {name(k)}={quoteattr(v)}" for k, v in e.attrib.items())
        if not len(e) and not e.text:
            yield f"<{tag}{declared}{said}/>"
            return
        yield f"<{tag}{declared}{said}>{escape(e.text or '')}"
        for child in e:
            yield from put(child, "")
            yield escape(child.tail or "")
        yield f"</{tag}>"

    declared = "".join(f" xmlns:{p}={quoteattr(u)}" for p, u in spaces)
    head = '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n'
    return (head + "".join(put(root, declared))).encode()


# What a part, or a deck, that cannot be lined up raises.
UNALIKE = (ValueError, KeyError, SyntaxError, RecursionError)


def merge(original: Source, baseline: Source, saved: Source) -> bytes | None:
    """The save, with what was not edited as the original has it; None if they
    are not three decks that can be lined up."""
    with (
        zipfile.ZipFile(original) as o,
        zipfile.ZipFile(baseline) as b,
        zipfile.ZipFile(saved) as s,
    ):
        decks = [Reading(Package(z)) for z in (o, b, s)]
        for deck in decks:
            if main_part(deck.parts) != PRESENTATION:
                return None
            if deck.root(PRESENTATION).tag != f"{P}presentation":
                return None  # ISO's strict dialect, which the editor does not write
        new = decks[2].parts
        Merger(decks[0], decks[1], decks[2], Carrier(decks[0].parts, new)).merge()
        out = io.BytesIO()
        new.write(out)
        return out.getvalue()
