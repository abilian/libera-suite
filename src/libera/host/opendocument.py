"""An OpenDocument file saved, with nothing lost that was not edited.

A save goes through the editor's model, which is Microsoft's and has no place
for much of what OpenDocument says. So three files are compared: the original,
what a save makes of it with no edit (the baseline), and the save. What the
last two say alike was not edited, and is the original's, as it was. What they
say otherwise is the edit, and is put into the original: a paragraph, a run of
its text, a cell, an attribute, one property of a style.

Where the three do not line up, the save is taken as it is for that part: no
worse than without this. `merge` refuses what it cannot judge (`UnmergeableError`).

Elements are compared by what they say: names of automatic styles, which are
numbered again at each save, by what the styles are, and pictures by their
bytes.
"""

from __future__ import annotations

import copy
import difflib
import gc
import hashlib
import io
import itertools
import re
import zipfile
from collections import defaultdict
from typing import TYPE_CHECKING, NamedTuple
from xml.etree import ElementTree as ET
from xml.sax.saxutils import escape, quoteattr

if TYPE_CHECKING:
    from collections.abc import Callable, Iterable, Iterator, Sequence

URN = "urn:oasis:names:tc:opendocument:xmlns:"
OFFICE, STYLE, TEXT, TABLE, DRAW = (
    f"{{{URN}{name}:1.0}}" for name in ("office", "style", "text", "table", "drawing")
)
MANIFEST = f"{{{URN}manifest:1.0}}"
PRESENTATION = f"{{{URN}presentation:1.0}}"
HREF = "{http://www.w3.org/1999/xlink}href"
XML_ID = "{http://www.w3.org/XML/1998/namespace}id"

# Numbered again by each save, or said of the save itself.
VOLATILE = {XML_ID, f"{DRAW}id", f"{TEXT}id", f"{DRAW}z-index", f"{STYLE}name"}
# Attributes that name a style, beside those that end in `style-name`.
NAMES_A_STYLE = {
    f"{STYLE}page-layout-name",
    f"{STYLE}next-style-name",
    f"{STYLE}parent-style-name",
}
PARAGRAPHS = {f"{TEXT}p", f"{TEXT}h"}
LIST, ITEM = f"{TEXT}list", f"{TEXT}list-item"
COLUMNS, ROWS = f"{TABLE}table-column", f"{TABLE}table-row"
CELLS = {f"{TABLE}table-cell", f"{TABLE}covered-table-cell"}
REPEATED = {
    COLUMNS: f"{TABLE}number-columns-repeated",
    ROWS: f"{TABLE}number-rows-repeated",
    **dict.fromkeys(CELLS, f"{TABLE}number-columns-repeated"),
}
# In a paragraph: what is text and what wraps it; the rest is one thing each.
SPACES, TAB, BREAK = f"{TEXT}s", f"{TEXT}tab", f"{TEXT}line-break"
WRAPS = {f"{TEXT}span", f"{TEXT}a"}
SOFT = f"{TEXT}soft-page-break"
MARKS = {
    f"{TEXT}{name}"
    for name in (
        "bookmark", "bookmark-start", "bookmark-end", "reference-mark",
        "reference-mark-start", "reference-mark-end", "soft-page-break",
        "alphabetical-index-mark", "toc-mark", "toc-mark-start", "toc-mark-end",
    )
}  # fmt: skip
# Parts of the package a document is read from.
CONTENT, STYLES, META = "content.xml", "styles.xml", "meta.xml"
LISTING, MIME = "META-INF/manifest.xml", "mimetype"
# What the editor does not know, and is not something else in the baseline.
UNKNOWN = {
    SOFT,
    *(
        f"{TEXT}{name}"
        for name in (
            "sequence-decls", "variable-decls", "user-field-decls",
            "dde-connection-decls",
            "alphabetical-index-auto-mark-file", "number",
        )
    ),
    *(
        f"{TABLE}{name}"
        for name in (
            "calculation-settings", "content-validations", "label-ranges",
            "table-source",
            "named-expressions", "database-ranges", "data-pilot-tables",
            "consolidation",
            "dde-links", "scenario", "desc", "title", "shapes", "detective",
        )
    ),
    f"{OFFICE}forms", f"{OFFICE}scripts", f"{OFFICE}event-listeners",
    f"{OFFICE}dde-source",
    f"{PRESENTATION}settings", f"{PRESENTATION}animations",
    f"{PRESENTATION}header-decl", f"{PRESENTATION}footer-decl",
    f"{PRESENTATION}date-time-decl",
    f"{{{URN}svg-compatible:1.0}}title", f"{{{URN}svg-compatible:1.0}}desc",
    f"{{{URN}animation:1.0}}par",
}  # fmt: skip
# What it makes of nothing.
MADE = {f"{PRESENTATION}notes", f"{OFFICE}forms", f"{TEXT}sequence-decls"}
# Of the document as it was: its signature, and what was drawn of it.
STALE = {"META-INF/documentsignatures.xml", "layout-cache"}
# As many children as are compared one with another: more is a table's, by runs.
MANY = 4000


class UnmergeableError(Exception):
    """The three files do not say what they would have to for a merge."""


# What an element says, by number: the same thing has the same one.
Canon = int


# What a file that cannot be merged raises: one that is no package, or is
# encrypted, or whose XML is not.
UNREADABLE = (
    UnmergeableError,
    zipfile.BadZipFile,
    ET.ParseError,
    KeyError,
    RecursionError,
)


class Sayings:
    """The numbers of what is said, in any of the three files."""

    def __init__(self) -> None:
        self._numbers: dict[object, int] = {}

    def number(self, said: object) -> int:
        return self._numbers.setdefault(said, len(self._numbers))


def _properties(style: ET.Element) -> dict[tuple[str, str], str]:
    return {(p.tag, k): v for p in style for k, v in p.attrib.items()}


class Document:
    """A package, read: its parts, and one of its XML parts with its styles."""

    def __init__(self, parts: dict[str, bytes], part: str, sayings: Sayings) -> None:
        self.parts = parts
        self.sayings = sayings
        self.root = _parse(parts[part])
        automatic = self.root.find(f"{OFFICE}automatic-styles")
        self.automatic = (
            automatic if automatic is not None else ET.Element(f"{OFFICE}automatic")
        )
        self.by_name: dict[str, list[ET.Element]] = defaultdict(list)
        for style in self.automatic:
            self.by_name[style.get(f"{STYLE}name", "")].append(style)
        self._canons: dict[ET.Element, Canon] = {}
        self._styles: dict[str, Canon] = {}

    def canon(self, e: ET.Element) -> Canon:
        """What an element says, for comparing."""
        found = self._canons.get(e)
        if found is None:
            said = (
                self.own(e),
                e.text or "",
                tuple((self.canon(c), c.tail or "") for c in e),
            )
            found = self._canons[e] = self.sayings.number(said)
        return found

    def own(self, e: ET.Element, but: str = "") -> Canon:
        """What it says itself, its content aside."""
        attributes = sorted(
            (k, self.value(k, v))
            for k, v in e.attrib.items()
            if k not in VOLATILE and k != but
        )
        return self.sayings.number((e.tag, *attributes))

    def unrepeated(self, e: ET.Element) -> Canon:
        """What it says, but how many times."""
        said = (
            self.own(e, REPEATED[e.tag]),
            e.text or "",
            tuple((self.canon(c), c.tail or "") for c in e),
        )
        return self.sayings.number(said)

    def value(self, name: str, value: str) -> str:
        if names_a_style(name):
            return str(self.style(value))
        if name == HREF and self.part_of(value):
            return self.digest(value)
        return value

    def style(self, name: str) -> Canon:
        """What a style is: an automatic one by what it says."""
        if name not in self.by_name:
            return self.sayings.number(("style", name))
        found = self._styles.get(name)
        if found is None:
            # One that names itself is told by that.
            self._styles[name] = self.sayings.number(("style", "itself"))
            every = tuple(self.canon(s) for s in self.by_name[name])
            found = self._styles[name] = self.sayings.number(("styles", every))
        return found

    def part_of(self, href: str) -> list[str]:
        """The parts a link within the package leads to: a picture, or all those
        of an object's folder."""
        name = href.removeprefix("./")
        if name in self.parts:
            return [name]
        return [n for n in self.parts if name and n.startswith(f"{name}/")]

    def digest(self, href: str) -> str:
        every = sorted(self.part_of(href))
        data = b"".join(self.parts[n] for n in every)
        return hashlib.sha256(data).hexdigest()


def names_a_style(attribute: str) -> bool:
    return attribute.endswith("style-name") or attribute in NAMES_A_STYLE


class Token(NamedTuple):
    """Of a paragraph's content: a character, or a thing, and what wraps it."""

    key: str  # what it is, for lining up
    wraps: tuple[ET.Element, ...]
    thing: ET.Element | None = None
    marks: tuple[ET.Element, ...] = ()  # of no width, before it


def tokens(paragraph: ET.Element) -> list[Token]:
    found: list[Token] = []
    marks: list[ET.Element] = []

    def put(key: str, wraps: tuple[ET.Element, ...], thing: ET.Element | None) -> None:
        found.append(Token(key, wraps, thing, tuple(marks)))
        marks.clear()

    def characters(text: str | None, wraps: tuple[ET.Element, ...]) -> None:
        # White space in a file is one space; those there are more of are told.
        for c in re.sub(r"[ \t\r\n]+", " ", text or ""):
            put(c, wraps, None)

    def visit(e: ET.Element, wraps: tuple[ET.Element, ...]) -> None:
        characters(e.text, wraps)
        for child in e:
            if child.tag in WRAPS:
                visit(child, (*wraps, child))
            elif child.tag == SPACES:
                for _ in range(int(child.get(f"{TEXT}c", "1"))):
                    put(" ", wraps, None)
            elif child.tag in {TAB, BREAK}:
                put("\t" if child.tag == TAB else "\n", wraps, child)
            elif child.tag in MARKS:
                marks.append(child)
            else:
                put(child.tag, wraps, child)
            characters(child.tail, wraps)

    visit(paragraph, ())
    if marks:
        found.append(Token("", (), None, tuple(marks)))
    return found


class Leaf(NamedTuple):
    """What is in a list, or beside lists, and the lists and items it is in."""

    element: ET.Element
    path: tuple[ET.Element, ...]


TEXTS = {*PARAGRAPHS, LIST}
LISTS = {LIST, ITEM, f"{TEXT}list-header"}


def _leaves(
    every: Iterable[ET.Element], path: tuple[ET.Element, ...] = ()
) -> list[Leaf]:
    found: list[Leaf] = []
    for e in every:
        if e.tag in LISTS:
            found += _leaves(e, (*path, e))
        else:
            found.append(Leaf(e, path))
    return found


class Run(NamedTuple):
    element: ET.Element
    times: int


def runs(elements: Iterable[ET.Element]) -> list[Run]:
    return [Run(e, int(e.get(REPEATED[e.tag], "1"))) for e in elements]


def sliced(every: Sequence[Run], start: int, end: int) -> Iterator[Run]:
    """The runs from one place to another, the first and the last cut."""
    at = 0
    for run in every:
        low, high = max(start, at), min(end, at + run.times)
        if low < high:
            yield Run(run.element, high - low)
        at += run.times
        if at >= end:
            return


def repeated(run: Run) -> ET.Element:
    made = copy.deepcopy(run.element)
    name = REPEATED[made.tag]
    made.attrib.pop(name, None)
    if run.times > 1:
        made.set(name, str(run.times))
    return made


class Merger:
    """The merge of one XML part of the three packages, into the original's."""

    def __init__(
        self,
        original: Document,
        baseline: Document,
        saved: Document,
        library: Library,
    ) -> None:
        self.o, self.b, self.s = original, baseline, saved
        self.library = library
        self._imported: dict[str, str] = {}
        self._made: dict[tuple[str, str, str], str] = {}

    # Elements

    def merge(self, o: ET.Element, b: ET.Element, s: ET.Element) -> ET.Element:
        if self.b.canon(b) == self.s.canon(s):
            return copy.deepcopy(o)
        if not (o.tag == b.tag == s.tag):
            drawn = self._merge_drawn(o, b, s)
            return self.take(s) if drawn is None else drawn
        made = ET.Element(o.tag, dict(o.attrib))
        made.tail = o.tail
        self._merge_attributes(made, o, b, s)
        if o.tag in PARAGRAPHS:
            self._merge_text(made, o, b, s)
            return made
        made.text = o.text if (b.text or "") == (s.text or "") else s.text
        if not (len(o) or len(b) or len(s)):
            return made
        try:
            if o.tag == f"{TABLE}table" and all(map(_is_grid, (o, b, s))):
                made.extend(self._merge_grid(o, b, s))
            else:
                made.extend(self._merge_children(list(o), list(b), list(s)))
        except UnmergeableError:
            if o.tag.startswith(OFFICE):
                raise  # the whole of it
            return self.take(s)
        return made

    def _merge_drawn(
        self, o: ET.Element, b: ET.Element, s: ET.Element
    ) -> ET.Element | None:
        """A shape the editor makes a frame of, in which the text was changed."""
        if not (o.tag.startswith(DRAW) and b.tag == s.tag):
            return None
        holders = [_holds_text(e) for e in (o, b, s)]
        if None in holders or self.b.own(b) != self.s.own(s):
            return None
        of_o, of_b, of_s = (h for h in holders if h is not None)
        for one, other in ((b, s), (of_b, of_s)):
            rest = [
                [d.canon(c) for c in e if c.tag not in TEXTS and c is not h]
                for d, e, h in ((self.b, one, of_b), (self.s, other, of_s))
            ]
            if rest[0] != rest[1]:
                return None
        made = copy.deepcopy(o)
        holder = _holds_text(made)
        if holder is None:
            return None
        texts = [[c for c in e if c.tag in TEXTS] for e in (of_o, of_b, of_s)]
        at = next((i for i, c in enumerate(holder) if c.tag in TEXTS), 0)
        for child in [c for c in holder if c.tag in TEXTS]:
            holder.remove(child)
        for i, child in enumerate(self._merge_children(*texts)):
            holder.insert(at + i, child)
        return made

    def _merge_attributes(
        self, made: ET.Element, o: ET.Element, b: ET.Element, s: ET.Element
    ) -> None:
        for name in set(b.attrib) | set(s.attrib):
            if name in VOLATILE or name in REPEATED.values():
                continue
            before, after = b.get(name), s.get(name)
            if names_a_style(name):
                if self.b.style(before or "") == self.s.style(after or ""):
                    continue
                if after is None:
                    made.attrib.pop(name, None)
                else:
                    made.set(name, self._merge_style(o.get(name), before, after))
            elif name == HREF:
                if after is not None and (
                    before is None
                    or self.b.value(name, before) != self.s.value(name, after)
                ):
                    made.set(name, self.library.part(self.s, after))
            elif before != after:
                if after is None:
                    made.attrib.pop(name, None)
                else:
                    made.set(name, after)

    def _merge_children(
        self, o: list[ET.Element], b: list[ET.Element], s: list[ET.Element]
    ) -> list[ET.Element]:
        if max(len(o), len(b), len(s)) > MANY:
            msg = f"{max(len(o), len(b), len(s))} elements side by side"
            raise UnmergeableError(msg)
        if any(e.tag == LIST for e in (*o, *b, *s)):
            found = self._merge_lists(o, b, s)
            if found is not None:
                return found
        mine, extras, segments, added = _line_up(o, b)
        of_saved = self._unchanged_and_changed(b, s)
        made: list[ET.Element] = [copy.deepcopy(e) for e in extras[-1]]
        taken: set[int] = set()
        segment_of = {
            j: n for n, (_, theirs) in enumerate(segments) for j in range(*theirs)
        }
        places = {e: i for i, e in enumerate(mine)}
        k = 0
        while k < len(s):
            j = of_saved.get(k)
            if j in added and self.b.canon(b[j]) == self.s.canon(s[k]):
                k += 1
                continue
            if j is None or j not in segment_of:
                made.append(self.take(s[k]))
                k += 1
                continue
            n = segment_of[j]
            ours, theirs = segments[n]
            if ours[1] - ours[0] == theirs[1] - theirs[0] == 1:
                i = ours[0]
                made.append(self.merge(mine[i], b[j], s[k]))
                made += [copy.deepcopy(e) for e in extras[places[mine[i]]]]
                k += 1
                continue
            # Some of the original's for some others of the baseline's: all of
            # them, if all of those are there as they were.
            count = theirs[1] - theirs[0]
            whole = (
                j == theirs[0]
                and n not in taken
                and all(
                    of_saved.get(k + d) == j + d
                    and self.b.canon(b[j + d]) == self.s.canon(s[k + d])
                    for d in range(count)
                )
            )
            if whole:
                taken.add(n)
                for e in mine[slice(*ours)]:
                    made.append(copy.deepcopy(e))
                    made += [copy.deepcopy(x) for x in extras[places[e]]]
                k += count
            else:
                made.append(self.take(s[k]))
                k += 1
        return made

    def _merge_lists(
        self, o: list[ET.Element], b: list[ET.Element], s: list[ET.Element]
    ) -> list[ET.Element] | None:
        """Where lists are cut otherwise: the editor makes one of each item, or
        of several lists one. What is in them is lined up, and stays in the
        original's. None where the lists themselves were changed."""
        mine, before, after = _leaves(o), _leaves(b), _leaves(s)
        ours, extras, segments, added = _line_up(
            [e.element for e in mine], [e.element for e in before]
        )
        if added or any(x[1] - x[0] != 1 or y[1] - y[0] != 1 for x, y in segments):
            return None
        of_before = {y[0]: ours[x[0]] for x, y in segments}
        was = self._unchanged_and_changed(
            [e.element for e in before], [e.element for e in after]
        )
        stays: dict[ET.Element, ET.Element] = {}  # of the original's, as it will be
        follow: dict[ET.Element | None, list[ET.Element]] = defaultdict(list)
        last: ET.Element | None = None
        for k, leaf in enumerate(after):
            j = was.get(k)
            e = None if j is None else of_before.get(j)
            if j is None or e is None:
                if k and not self._same_list(self.s, after[k - 1], self.s, leaf):
                    return None
                follow[last].append(self.take(leaf.element))
                continue
            if not self._same_list(self.b, before[j], self.s, leaf):
                return None
            stays[e] = self.merge(e, before[j].element, leaf.element)
            last = e
        if follow[None] and (not mine or mine[0].path):
            return None
        keeps = {e for every in extras.values() for e in every}

        def put(e: ET.Element) -> list[ET.Element]:
            if e.tag not in LISTS:
                if e in stays:
                    return [stays[e], *follow.get(e, ())]
                return [copy.deepcopy(e)] if e in keeps else []
            made = ET.Element(e.tag, dict(e.attrib))
            made.text, made.tail = e.text, e.tail
            for child in e:
                if child.tag != ITEM:
                    made.extend(put(child))
                    continue
                item = ET.Element(child.tag, dict(child.attrib))
                new: list[ET.Element] = []
                for leaf in child:
                    if leaf.tag in LISTS or leaf not in stays:
                        item.extend(put(leaf))
                    else:
                        item.append(stays[leaf])
                        new += follow.get(leaf, ())
                if len(item):
                    made.append(item)
                for leaf in new:
                    ET.SubElement(made, ITEM).append(leaf)
            return [made] if len(made) else []

        return [*follow[None], *(x for e in o for x in put(e))]

    @staticmethod
    def _same_list(one: Document, a: Leaf, other: Document, b: Leaf) -> bool:
        """At the same level of a list that is made the same."""
        looks = [
            [d.own(e) for e in leaf.path if e.tag == LIST and e.attrib]
            for d, leaf in ((one, a), (other, b))
        ]
        return len(a.path) == len(b.path) and looks[0][:1] == looks[1][:1]

    def _unchanged_and_changed(
        self, b: list[ET.Element], s: list[ET.Element]
    ) -> dict[int, int]:
        """Of each of the save's, the baseline's that it was."""
        before = [self.b.canon(e) for e in b]
        after = [self.s.canon(e) for e in s]
        found: dict[int, int] = {}
        for kind, b1, b2, s1, s2 in _opcodes(before, after):
            if kind == "equal":
                found |= dict(zip(range(s1, s2), range(b1, b2), strict=True))
            elif kind == "replace":
                for j, k in _pair([b[j] for j in range(b1, b2)], s[s1:s2]):
                    found[s1 + k] = b1 + j
        return found

    # Text

    def _merge_text(
        self, made: ET.Element, o: ET.Element, b: ET.Element, s: ET.Element
    ) -> None:
        mine, before, after = tokens(o), tokens(b), tokens(s)
        if not _same_text(mine, before):
            # What the editor makes of it is something else: as it has it.
            taken = self.take(s)
            made.text = taken.text
            made.extend(list(taken))
            return
        mine = [t for t in mine if t.key]
        last = tokens(o)[len(mine) :]
        before = [t for t in before if t.key]
        after = [t for t in after if t.key]
        was: dict[int, int] = {}
        for kind, b1, b2, s1, s2 in _opcodes(
            [t.key for t in before], [t.key for t in after]
        ):
            if kind == "equal":
                was |= dict(zip(range(s1, s2), range(b1, b2), strict=True))
        out: list[Token] = []
        put: list[int] = []  # of the original's, those that are in
        for k, token in enumerate(after):
            j = was.get(k)
            if j is None:
                out.append(self._typed(k, after, was, mine, before))
                continue
            t = mine[j]
            same = self._wraps(self.b, before[j]) == self._wraps(self.s, token)
            wraps = t.wraps if same else self._rewrap(t, before[j], token)
            thing = t.thing
            theirs = before[j].thing
            if token.thing is not None and theirs is not None and thing is not None:
                thing = self.merge(thing, theirs, token.thing)
            # The marks of those that are gone since the last one stay.
            marks: list[ET.Element] = []
            for gone in range(put[-1] + 1 if put else 0, j):
                marks += mine[gone].marks
            put.append(j)
            out.append(Token(t.key, wraps, thing, (*marks, *t.marks)))
        ends = tuple(
            m for t in [*mine[put[-1] + 1 if put else 0 :], *last] for m in t.marks
        )
        out.append(Token("", (), None, ends))
        _write(made, out)

    @staticmethod
    def _wraps(document: Document, token: Token) -> tuple[Canon, ...]:
        # A span that says nothing is none.
        return tuple(
            document.own(e)
            for e in token.wraps
            if any(k not in VOLATILE for k in e.attrib)
        )

    def _typed(
        self,
        k: int,
        after: list[Token],
        was: dict[int, int],
        mine: list[Token],
        before: list[Token],
    ) -> Token:
        """A character that was not there: in the run of the one beside it, when
        the editor has the two in one."""
        token = after[k]
        thing = None if token.thing is None else self.take(token.thing)
        for step in (-1, 1):
            n = k + step
            while 0 <= n < len(after) and n not in was:
                n += step
            if 0 <= n < len(after) and self._wraps(self.s, after[n]) == self._wraps(
                self.s, token
            ):
                j = was[n]
                same = self._wraps(self.b, before[j]) == self._wraps(self.s, after[n])
                if same:
                    return Token(token.key, mine[j].wraps, thing)
        return Token(token.key, tuple(self._alone(e) for e in token.wraps), thing)

    def _rewrap(
        self, mine: Token, before: Token, after: Token
    ) -> tuple[ET.Element, ...]:
        """The run's look was changed: the original's, with the change in it."""
        if len(mine.wraps) == len(before.wraps) == len(after.wraps) == 1:
            o, b, s = mine.wraps[0], before.wraps[0], after.wraps[0]
            if o.tag == b.tag == s.tag:
                made = ET.Element(o.tag, dict(o.attrib))
                self._merge_attributes(made, o, b, s)
                return (made,)
        return tuple(self._alone(e) for e in after.wraps)

    def _alone(self, e: ET.Element) -> ET.Element:
        made = ET.Element(e.tag)
        made.attrib.update(self._taken_attributes(e))
        return made

    # Sheets

    def _merge_grid(
        self, o: ET.Element, b: ET.Element, s: ET.Element
    ) -> list[ET.Element]:
        """A table's columns and rows, by their places: each file repeats those
        that are alike in its own way."""

        def parts(e: ET.Element) -> tuple[list[ET.Element], list[Run], list[Run]]:
            rest = [c for c in e if c.tag not in {COLUMNS, ROWS}]
            return (
                rest,
                runs(c for c in e if c.tag == COLUMNS),
                runs(c for c in e if c.tag == ROWS),
            )

        of_o, of_b, of_s = parts(o), parts(b), parts(s)
        rest = self._merge_children(of_o[0], of_b[0], of_s[0])
        columns = self._merge_runs(of_o[1], of_b[1], of_s[1], self.merge)
        rows = self._merge_runs(of_o[2], of_b[2], of_s[2], self._merge_row)
        first = [e for e in rest if e.tag != f"{TABLE}named-expressions"]
        last = [e for e in rest if e.tag == f"{TABLE}named-expressions"]
        return [*first, *columns, *rows, *last]

    def _merge_row(self, o: ET.Element, b: ET.Element, s: ET.Element) -> ET.Element:
        if self.b.canon(b) == self.s.canon(s):
            return copy.deepcopy(o)
        made = ET.Element(o.tag, dict(o.attrib))
        self._merge_attributes(made, o, b, s)
        made.extend(self._merge_runs(runs(o), runs(b), runs(s), self.merge))
        return made

    def _merge_runs(
        self,
        o: list[Run],
        b: list[Run],
        s: list[Run],
        merge: Callable[[ET.Element, ET.Element, ET.Element], ET.Element],
    ) -> list[ET.Element]:
        made: list[ET.Element] = []

        def put(run: Run) -> None:
            made.append(repeated(run))

        for kind, b1, b2, s1, s2 in _run_opcodes(
            [(self.b.unrepeated(r.element), r.times) for r in b],
            [(self.s.unrepeated(r.element), r.times) for r in s],
        ):
            if kind == "equal":
                for run in sliced(o, b1, b2):
                    put(run)
            elif kind == "replace" and b2 - b1 == s2 - s1:
                # Cut where any of the three begins another run.
                cuts = {b1, b2}
                for every, base in ((o, 0), (b, 0), (s, b1 - s1)):
                    at = base
                    for run in every:
                        cuts |= {at} if b1 < at < b2 else set()
                        at += run.times
                for low, high in _between(sorted(cuts)):
                    theirs = next(sliced(s, low - b1 + s1, high - b1 + s1))
                    mine = next(sliced(o, low, high), None)
                    was = next(sliced(b, low, high))
                    e = (
                        self.take(theirs.element)
                        if mine is None
                        else merge(mine.element, was.element, theirs.element)
                    )
                    put(Run(e, high - low))
            else:
                for run in sliced(s, s1, s2):
                    put(Run(self.take(run.element), run.times))
        # What the original has beyond where the baseline ends.
        end = sum(r.times for r in b)
        for run in sliced(o, end, sum(r.times for r in o)):
            put(run)
        return made

    # What the save has and the original has not

    def take(self, e: ET.Element) -> ET.Element:
        """An element of the save's, with its styles and its pictures."""
        made = ET.Element(e.tag)
        made.attrib.update(self._taken_attributes(e))
        made.text, made.tail = e.text, e.tail
        made.extend([self.take(c) for c in e])
        return made

    def _taken_attributes(self, e: ET.Element) -> dict[str, str]:
        return {k: self._taken_value(k, v) for k, v in e.attrib.items()}

    def _taken_value(self, name: str, value: str) -> str:
        if names_a_style(name):
            return self.take_style(value)
        if name == HREF and self.s.part_of(value):
            return self.library.part(self.s, value)
        return value

    def take_style(self, name: str) -> str:
        if not name:
            return name
        if name not in self.s.by_name:
            return self.library.named(name)
        if name not in self._imported:
            new = self.library.new_name(name)
            self._imported[name] = new
            for style in self.s.by_name[name]:
                made = self.take(style)
                made.set(f"{STYLE}name", new)
                self.library.add_automatic(self.o, made)
        return self._imported[name]

    def _merge_style(self, o: str | None, b: str | None, s: str) -> str:
        """A style in which the change from `b` to `s` is made to `o`."""
        if s not in self.s.by_name:
            return self.take_style(s)
        after = self.s.by_name[s]
        mine = self.o.by_name.get(o or "", [])
        before = self.b.by_name.get(b or "", [])
        if len(after) != 1 or len(mine) > 1 or len(before) > 1:
            return self.take_style(s)
        key = (o or "", b or "", s)
        if key in self._made:
            return self._made[key]
        family = after[0].get(f"{STYLE}family")
        if mine and (
            mine[0].tag != after[0].tag or mine[0].get(f"{STYLE}family") != family
        ):
            return self.take_style(s)
        if after[0].tag != f"{STYLE}style":
            return self.take_style(s)
        made = (
            copy.deepcopy(mine[0])
            if mine
            else ET.Element(f"{STYLE}style", {f"{STYLE}family": family or ""})
        )
        if not mine and o:
            made.set(f"{STYLE}parent-style-name", o)
        old = before[0] if before else ET.Element(f"{STYLE}style")
        if not before and b and not after[0].get(f"{STYLE}parent-style-name"):
            return self.take_style(s)
        was_parent = old.get(f"{STYLE}parent-style-name") if before else b
        for name in set(old.attrib) | set(after[0].attrib):
            if name in {f"{STYLE}name", f"{STYLE}family"}:
                continue
            then = was_parent if name == f"{STYLE}parent-style-name" else old.get(name)
            now = after[0].get(name)
            if names_a_style(name) and self.b.style(then or "") == self.s.style(
                now or ""
            ):
                continue
            if then != now:
                if now is None:
                    made.attrib.pop(name, None)
                else:
                    made.set(name, self._taken_value(name, now))
        self.merge_properties(made, old, after[0])
        new = self.library.new_name(o or s)
        made.set(f"{STYLE}name", new)
        self.library.add_automatic(self.o, made)
        self._made[key] = new
        return new

    def merge_properties(
        self, made: ET.Element, old: ET.Element, new: ET.Element
    ) -> None:
        before, after = _properties(old), _properties(new)
        for tag, name in set(before) | set(after):
            if before.get((tag, name)) == after.get((tag, name)):
                continue
            of = made.find(tag)
            if (tag, name) in after:
                if of is None:
                    of = ET.SubElement(made, tag)
                of.set(name, self._taken_value(name, after[tag, name]))
            elif of is not None:
                of.attrib.pop(name, None)
        # Tabs, columns, a background's picture: all of them, or none.
        for tag in {p.tag for p in new} | {p.tag for p in old}:
            was, now = old.find(tag), new.find(tag)
            then = [self.b.canon(c) for c in was] if was is not None else []
            since = [self.s.canon(c) for c in now] if now is not None else []
            if then == since:
                continue
            of = made.find(tag)
            if of is None:
                of = ET.SubElement(made, tag)
            for child in list(of):
                of.remove(child)
            of.extend([self.take(c) for c in now] if now is not None else [])


def named_styles(document: Document) -> Iterator[ET.Element]:
    for holder in (f"{OFFICE}styles", f"{OFFICE}master-styles"):
        found = document.root.find(holder)
        yield from () if found is None else found


class Library:
    """What is put into the original besides its text: styles, fonts, pictures."""

    def __init__(
        self,
        parts: dict[str, bytes],
        original: Document,
        saved: Document,
    ) -> None:
        self.parts = parts
        self.o, self.s = original, saved  # their styles.xml
        self.added: dict[str, str] = {}  # parts of the save's, under their names here
        self._mine = {
            (s.get(f"{STYLE}family"), s.get(f"{STYLE}name", "")): s
            for s in named_styles(original)
        }
        self._names = {name for _, name in self._mine}
        self._theirs = defaultdict(list)
        for s in named_styles(saved):
            self._theirs[s.get(f"{STYLE}name", "")].append(s)
        self._alike = {
            _plain(text): s.get(f"{STYLE}name", "")
            for s in named_styles(original)
            for text in (s.get(f"{STYLE}name", ""), s.get(f"{STYLE}display-name", ""))
            if text
        }
        self._taken: dict[str, str] = {}
        self._number = 0
        self.used = {
            s.get(f"{STYLE}name", "") for d in (original,) for s in d.root.iter()
        }

    def new_name(self, like: str) -> str:
        while True:
            self._number += 1
            name = f"{like}_e{self._number}"
            if name not in self.used:
                self.used.add(name)
                return name

    @staticmethod
    def add_automatic(document: Document, style: ET.Element) -> None:
        document.automatic.append(style)
        document.by_name[style.get(f"{STYLE}name", "")].append(style)

    def named(self, name: str) -> str:
        """The original's name for a style of the save's, which is taken if it
        has none like it."""
        if name in self._names:
            return name
        alike = self._alike.get(_plain(name))
        if alike is None and any(
            s.tag == f"{STYLE}master-page" for s in self._theirs.get(name, ())
        ):
            # A layout, which the editor makes a page style of: its master's.
            alike = self._alike.get(re.sub(r"\d+$", "", _plain(name)))
        if alike:
            return alike
        if name not in self._taken:
            self._taken[name] = name
            for style in self._theirs.get(name, []):
                holder = self.o.root.find(f"{OFFICE}styles")
                if holder is None:
                    msg = "the original has no styles"
                    raise UnmergeableError(msg)
                made = copy.deepcopy(style)
                for e in made.iter():
                    for key, value in e.attrib.items():
                        if names_a_style(key) and key != f"{STYLE}name":
                            e.set(key, self.named(value))
                if style.tag in {f"{STYLE}master-page", f"{STYLE}page-layout"}:
                    # Its page layout would have to come too.
                    msg = f"another page style: {name}"
                    raise UnmergeableError(msg)
                holder.append(made)
        return self._taken[name]

    def part(self, saved: Document, href: str) -> str:
        """A picture or an object of the save's, put in, and the link to it."""
        found = saved.part_of(href)
        if not found:
            return href
        base = href.removeprefix("./")
        new = self.added.get(base)
        if new is None:
            same = all(self.parts.get(n) == saved.parts[n] for n in found)
            new = base if same or not any(n in self.parts for n in found) else None
            number = 0
            while new is None:
                number += 1
                stem, dot, end = base.rpartition(".")
                tried = f"{stem}_e{number}.{end}" if dot else f"{base}_e{number}"
                if not any(n == tried or n.startswith(f"{tried}/") for n in self.parts):
                    new = tried
            self.added[base] = new
            for n in found:
                self.parts[new + n.removeprefix(base)] = saved.parts[n]
        return ("./" if href.startswith("./") else "") + new


# Lining up --------------------------------------------------------------------


def _opcodes(a: Sequence, b: Sequence) -> list[tuple[str, int, int, int, int]]:
    """difflib's, over what is between the same beginning and the same end."""
    start = 0
    while start < min(len(a), len(b)) and a[start] == b[start]:
        start += 1
    end = 0
    while end < min(len(a), len(b)) - start and a[-1 - end] == b[-1 - end]:
        end += 1
    found = [("equal", 0, start, 0, start)] if start else []
    middle = difflib.SequenceMatcher(
        None, a[start : len(a) - end], b[start : len(b) - end], autojunk=False
    )
    found += [
        (kind, a1 + start, a2 + start, b1 + start, b2 + start)
        for kind, a1, a2, b1, b2 in middle.get_opcodes()
    ]
    if end:
        found.append(("equal", len(a) - end, len(a), len(b) - end, len(b)))
    return found


def _run_opcodes(
    a: list[tuple[Canon, int]], b: list[tuple[Canon, int]]
) -> list[tuple[str, int, int, int, int]]:
    """Of runs of things that are alike: where they are the same, by place."""
    a, b = _joined(a), _joined(b)
    places_a, places_b = _places(a), _places(b)
    found: list[tuple[str, int, int, int, int]] = []
    for kind, a1, a2, b1, b2 in _opcodes(a, b):
        if (
            kind != "replace"
            or places_a[a2] - places_a[a1] == places_b[b2] - places_b[b1]
        ):
            found.append((kind, places_a[a1], places_a[a2], places_b[b1], places_b[b2]))
            continue
        # Runs of other lengths: the last of them is often only longer.
        found += [
            ("delete", places_a[a1], places_a[a2], places_b[b1], places_b[b1]),
            ("insert", places_a[a2], places_a[a2], places_b[b1], places_b[b2]),
        ]
    return found


def _joined(every: list[tuple[Canon, int]]) -> list[tuple[Canon, int]]:
    made: list[tuple[Canon, int]] = []
    for canon, count in every:
        if made and made[-1][0] == canon:
            made[-1] = (canon, made[-1][1] + count)
        else:
            made.append((canon, count))
    return made


def _places(every: list[tuple[Canon, int]]) -> list[int]:
    places = [0]
    for _, count in every:
        places.append(places[-1] + count)
    return places


def _between(every: Sequence[int]) -> Iterator[tuple[int, int]]:
    yield from itertools.pairwise(every)


Span = tuple[int, int]


class LinedUp(NamedTuple):
    """Which of the original's is which of the baseline's."""

    mine: list[ET.Element]  # of the original's, those that are in the baseline
    extras: dict[int, list[ET.Element]]  # and those that are not, after which
    segments: list[tuple[Span, Span]]  # one for one, or some for some others
    added: set[int]  # of the baseline's, what the editor makes and nobody wrote


def _kind(e: ET.Element) -> str:
    """One kind for all that is drawn: the editor makes frames of shapes."""
    return DRAW if e.tag.startswith(DRAW) and e.tag != f"{DRAW}page" else e.tag


def _line_up(o: list[ET.Element], b: list[ET.Element]) -> LinedUp:
    of_o, of_b = {e.tag for e in o}, {e.tag for e in b}
    alone = {e for e in o if e.tag in UNKNOWN and e.tag not in of_b}
    mine = [e for e in o if e not in alone]
    added = {j for j, e in enumerate(b) if e.tag in MADE and e.tag not in of_o}
    theirs = [j for j in range(len(b)) if j not in added]
    ops = _opcodes(
        [(_kind(e), _said(e)) for e in mine],
        [(_kind(b[j]), _said(b[j])) for j in theirs],
    )
    if [_kind(e) for e in mine] == [_kind(b[j]) for j in theirs]:
        ops = [("equal", 0, len(mine), 0, len(theirs))]
    elif any(op[0] == "delete" for op in ops) and any(op[0] == "insert" for op in ops):
        # One thing may be in both, as another kind and elsewhere: all that is
        # between the first and the last of them is for all the other's.
        odd = [op for op in ops if op[0] != "equal"]
        first, last = odd[0], odd[-1]
        whole = ("replace", first[1], last[2], first[3], last[4])
        before = [op for op in ops if op[2] <= first[1] and op[4] <= first[3]]
        after = [op for op in ops if op[1] >= last[2] and op[3] >= last[4]]
        ops = [
            *(op for op in before if op[0] == "equal"),
            whole,
            *(op for op in after if op[0] == "equal"),
        ]
    segments: list[tuple[Span, Span]] = []
    for kind, o1, o2, b1, b2 in ops:
        alike = [_kind(e) for e in mine[o1:o2]] == [_kind(b[j]) for j in theirs[b1:b2]]
        if kind == "equal" or alike:
            segments += [
                ((o1 + d, o1 + d + 1), (theirs[b1 + d], theirs[b1 + d] + 1))
                for d in range(b2 - b1)
            ]
        elif b1 == b2:
            alone |= set(mine[o1:o2])
        else:
            span = (theirs[b1], theirs[b2 - 1] + 1)
            if span[1] - span[0] != b2 - b1:
                msg = "what the editor adds is among what it changes"
                raise UnmergeableError(msg)
            segments.append(((o1, o2), span))
    extras: dict[int, list[ET.Element]] = defaultdict(list)
    last_one = -1
    places = {e: i for i, e in enumerate(mine)}
    for e in o:
        if e in alone:
            extras[last_one].append(e)
        else:
            last_one = places[e]
    return LinedUp(mine, extras, segments, added)


def _pair(
    before: list[ET.Element], after: list[ET.Element]
) -> Iterator[tuple[int, int]]:
    """Of some that were changed, which is which: in order, by kind and text."""
    if [e.tag for e in before] == [e.tag for e in after]:
        yield from ((i, i) for i in range(len(before)))
        return
    start = 0
    for k, s in enumerate(after):
        best, at = 0.5, None
        for j in range(start, len(before)):
            if before[j].tag != s.tag:
                continue
            alike = difflib.SequenceMatcher(
                None, _said(before[j])[:500], _said(s)[:500]
            ).quick_ratio()
            if alike > best:
                best, at = alike, j
        if at is not None:
            yield at, k
            start = at + 1


def _said(e: ET.Element) -> str:
    """Its text, without spaces, which are told in several ways."""
    if e.tag in PARAGRAPHS or not len(e):
        return "".join("".join(e.itertext()).split())
    every = [c for c in e.iter() if c.tag in PARAGRAPHS]
    return "".join("".join("".join(c.itertext()).split()) for c in every)


def _same_text(a: list[Token], b: list[Token]) -> bool:
    return [t.key for t in a if t.key] == [t.key for t in b if t.key]


def _holds_text(drawn: ET.Element) -> ET.Element | None:
    if drawn.tag == f"{DRAW}frame":
        return drawn.find(f"{DRAW}text-box")
    return drawn


def _is_grid(table: ET.Element) -> bool:
    """With neither groups nor heads, which would be another level."""
    kinds = {c.tag for c in table}
    return ROWS in kinds and not any(
        "group" in kind or "header" in kind or kind.endswith("}table-rows")
        for kind in kinds
    )


def _plain(name: str) -> str:
    """A style's name, however each writes it: `Heading_20_1`, `Heading1`."""
    said = re.sub(r"_([0-9a-f]{2})_", lambda m: chr(int(m[1], 16)), name)
    return re.sub(r"[^a-z0-9]", "", said.lower())


# Writing ----------------------------------------------------------------------


def _write(paragraph: ET.Element, every: list[Token]) -> None:
    """Tokens, as a paragraph's content."""
    paragraph.text = None
    open_: list[tuple[ET.Element, ET.Element]] = []  # what wraps, and as it is here

    def inside() -> ET.Element:
        return open_[-1][1] if open_ else paragraph

    def text(value: str) -> None:
        at = inside()
        if len(at):
            at[-1].tail = (at[-1].tail or "") + value
        else:
            at.text = (at.text or "") + value

    blank = True  # a space here, or after another, is told
    for token in every:
        shared = 0
        while (
            shared < min(len(open_), len(token.wraps))
            and open_[shared][0] is token.wraps[shared]
        ):
            shared += 1
        del open_[shared:]
        for mark in token.marks:
            kept = copy.deepcopy(mark)
            kept.tail = None
            inside().append(kept)
        for wrap in token.wraps[shared:]:
            made = ET.SubElement(inside(), wrap.tag, dict(wrap.attrib))
            open_.append((wrap, made))
        if not token.key:
            continue
        if token.thing is not None:
            kept = copy.deepcopy(token.thing)
            kept.tail = None
            inside().append(kept)
            blank = True
        elif token.key == "\t":
            ET.SubElement(inside(), TAB)
            blank = True
        elif token.key == "\n":
            ET.SubElement(inside(), BREAK)
            blank = True
        elif token.key == " " and blank:
            at = inside()
            if len(at) and at[-1].tag == SPACES and not at[-1].tail:
                at[-1].set(f"{TEXT}c", str(int(at[-1].get(f"{TEXT}c", "1")) + 1))
            else:
                ET.SubElement(at, SPACES)
        else:
            text(token.key)
            blank = token.key == " "


def _parse(data: bytes) -> ET.Element:
    if b"<!DOCTYPE" in data or b"<!ENTITY" in data:
        msg = "it declares a document type"
        raise UnmergeableError(msg)
    return ET.fromstring(data)


def spaces_of(*every: bytes) -> dict[str, str]:
    """The prefixes the documents declare, by their namespaces."""
    found: dict[str, str] = {}
    taken: set[str] = set()
    for data in every:
        for _, (prefix, uri) in ET.iterparse(io.BytesIO(data), ("start-ns",)):
            if uri in found:
                continue
            name = prefix or "ns"
            while name in taken:
                name += "x"
            found[uri] = name
            taken.add(name)
    return found


def write(root: ET.Element, spaces: dict[str, str]) -> bytes:
    """With every prefix declared, used or not: formulas name one in their text."""
    out = ['<?xml version="1.0" encoding="UTF-8"?>\n']
    names: dict[str, str] = {}

    def name(tag: str) -> str:
        if tag not in names:
            uri, _, local = tag[1:].rpartition("}") if tag[0] == "{" else ("", "", tag)
            prefix = (
                "xml" if uri.endswith("XML/1998/namespace") else spaces.get(uri, "")
            )
            names[tag] = f"{prefix}:{local}" if prefix else local
        return names[tag]

    def put(e: ET.Element, declared: str) -> None:
        tag = name(e.tag)
        said = "".join(f" {name(k)}={quoteattr(v)}" for k, v in e.attrib.items())
        if not len(e) and not e.text:
            out.append(f"<{tag}{declared}{said}/>")
            return
        out.append(f"<{tag}{declared}{said}>{escape(e.text or '')}")
        for child in e:
            put(child, "")
            out.append(escape(child.tail or ""))
        out.append(f"</{tag}>")

    put(
        root,
        "".join(
            f" xmlns:{prefix}={quoteattr(uri)}"
            for uri, prefix in spaces.items()
            if prefix != "xml"
        ),
    )
    return "".join(out).encode()


# The whole ---------------------------------------------------------------------


def merge(original: bytes, baseline: bytes, saved: bytes) -> bytes:
    """The original, with what was changed from the baseline to the save."""
    # A large sheet is half a million elements, none of them garbage.
    collecting = gc.isenabled()
    gc.disable()
    try:
        return _merge(original, baseline, saved)
    finally:
        if collecting:
            gc.enable()


def _merge(original: bytes, baseline: bytes, saved: bytes) -> bytes:
    o, b, s = (_read(data) for data in (original, baseline, saved))
    for parts in (o, b, s):
        if CONTENT not in parts or STYLES not in parts:
            msg = "not a whole OpenDocument package"
            raise UnmergeableError(msg)
    sayings = Sayings()
    styles = [Document(parts, STYLES, sayings) for parts in (o, b, s)]
    contents = [Document(parts, CONTENT, sayings) for parts in (o, b, s)]
    if not any(_differ(*every[1:]) for every in (styles, contents)):
        return original
    if b"<text:tracked-changes" in o[CONTENT]:
        msg = "it has tracked changes"
        raise UnmergeableError(msg)
    result = dict(o)
    library = Library(result, styles[0], styles[2])
    library.used |= {e.get(f"{STYLE}name", "") for e in contents[0].automatic}
    body = Merger(contents[0], contents[1], contents[2], library)
    _merge_body(body)
    looks = Merger(styles[0], styles[1], styles[2], library)
    _merge_styles(looks)
    _merge_fonts(contents[0], contents[2])
    _merge_fonts(styles[0], styles[2])
    if META in o and META in b and META in s:
        result[META] = _merge_meta(o[META], b[META], s[META])
    for part, document in ((CONTENT, contents[0]), (STYLES, styles[0])):
        result[part] = write(document.root, spaces_of(o[part], s[part]))
    for name in [n for n in result if n in STALE or n.startswith("Thumbnails/")]:
        del result[name]
    result[LISTING] = _merge_listing(result, o, s, library)
    return _package(result)


def _differ(b: Document, s: Document) -> bool:
    """But for automatic styles, which are told where they are used."""
    said = [
        [d.canon(e) for e in d.root if e.tag != f"{OFFICE}automatic-styles"]
        for d in (b, s)
    ]
    return said[0] != said[1]


def _merge_body(merger: Merger) -> None:
    bodies = [d.root.find(f"{OFFICE}body") for d in (merger.o, merger.b, merger.s)]
    if any(e is None or len(e) != 1 for e in bodies):
        msg = "no body"
        raise UnmergeableError(msg)
    o, b, s = (e[0] for e in bodies if e is not None)
    made = merger.merge(o, b, s)
    holder = bodies[0]
    if holder is not None:
        holder[0] = made


def _merge_styles(merger: Merger) -> None:
    """The styles that have a name, and the pages, where they were changed."""
    before = dict(_told_apart(merger.b))
    for key, s in _told_apart(merger.s):
        b = before.get(key)
        if b is None or merger.b.canon(b) == merger.s.canon(s):
            continue
        o = _same_named(merger.o, s)
        if o is None:
            msg = f"a style of the save's alone was changed: {key}"
            raise UnmergeableError(msg)
        if s.tag == f"{STYLE}master-page":
            _merge_page(merger, o, b, s)
        elif s.tag == f"{STYLE}style":
            merger.merge_properties(o, b, s)
        else:
            msg = f"a {s.tag} was changed"
            raise UnmergeableError(msg)


def _told_apart(document: Document) -> Iterator[tuple[object, ET.Element]]:
    seen: dict[object, int] = defaultdict(int)
    for e in named_styles(document):
        key = (
            e.tag,
            e.get(f"{STYLE}family"),
            e.get(f"{STYLE}name", e.get(f"{DRAW}name", "")),
        )
        seen[key] += 1
        yield (*key, seen[key]), e


def _same_named(document: Document, like: ET.Element) -> ET.Element | None:
    name = _plain(like.get(f"{STYLE}name", ""))
    family = like.get(f"{STYLE}family")
    for e in named_styles(document):
        if e.tag != like.tag or e.get(f"{STYLE}family") != family:
            continue
        said = (e.get(f"{STYLE}name", ""), e.get(f"{STYLE}display-name", ""))
        if name in {_plain(n) for n in said if n}:
            return e
    return None


def _merge_page(merger: Merger, o: ET.Element, b: ET.Element, s: ET.Element) -> None:
    made = merger.merge(o, b, s)
    o.attrib.clear()
    o.attrib.update(made.attrib)
    for child in list(o):
        o.remove(child)
    o.extend(list(made))


def _merge_fonts(o: Document, s: Document) -> None:
    mine, theirs = (d.root.find(f"{OFFICE}font-face-decls") for d in (o, s))
    if theirs is None:
        return
    if mine is None:
        mine = ET.Element(f"{OFFICE}font-face-decls")
        at = 0
        for i, e in enumerate(o.root):
            if e.tag == f"{OFFICE}scripts":
                at = i + 1
        o.root.insert(at, mine)
    has = {e.get(f"{STYLE}name") for e in mine}
    used = {v for e in o.root.iter() for k, v in e.attrib.items() if "font-name" in k}
    for e in theirs:
        name = e.get(f"{STYLE}name")
        if name not in has and name in used:
            mine.append(copy.deepcopy(e))


def _merge_meta(o: bytes, b: bytes, s: bytes) -> bytes:
    roots = [_parse(data) for data in (o, b, s)]
    mine, before, after = (r.find(f"{OFFICE}meta") for r in roots)
    if mine is None or before is None or after is None:
        return o
    for e in after:
        was, now = before.find(e.tag), mine.find(e.tag)
        if len(after.findall(e.tag)) > 1 or (was is not None and was.text == e.text):
            continue
        if was is None and now is not None:
            continue  # said by every save
        if now is None:
            mine.append(copy.deepcopy(e))
        else:
            now.text = e.text
    return write(roots[0], spaces_of(o, s))


def _merge_listing(
    result: dict[str, bytes],
    o: dict[str, bytes],
    s: dict[str, bytes],
    library: Library,
) -> bytes:
    root, theirs = _parse(o[LISTING]), _parse(s[LISTING])
    has = {e.get(f"{MANIFEST}full-path") for e in root}
    kinds = {
        e.get(f"{MANIFEST}full-path"): e.get(f"{MANIFEST}media-type", "")
        for e in theirs
    }
    for e in list(root):
        path = e.get(f"{MANIFEST}full-path", "")
        if path in o and path not in result:
            root.remove(e)
    for base, new in library.added.items():
        for name in result:
            if name != new and not name.startswith(f"{new}/"):
                continue
            if name not in has:
                old = base + name.removeprefix(new)
                said = {
                    f"{MANIFEST}full-path": name,
                    f"{MANIFEST}media-type": kinds.get(old, ""),
                }
                ET.SubElement(root, f"{MANIFEST}file-entry", said)
    return write(root, spaces_of(o[LISTING], s[LISTING]))


def _read(data: bytes) -> dict[str, bytes]:
    with zipfile.ZipFile(io.BytesIO(data)) as z:
        return {n: z.read(n) for n in z.namelist()}


def _package(parts: dict[str, bytes]) -> bytes:
    out = io.BytesIO()
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as z:
        if MIME in parts:
            # First, and as it is, so that it can be read without unpacking.
            z.writestr(zipfile.ZipInfo(MIME), parts[MIME], zipfile.ZIP_STORED)
        for name, data in parts.items():
            if name != MIME:
                z.writestr(name, data)
    return out.getvalue()
