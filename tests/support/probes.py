"""Documents made of probes: one thing each that the schema allows, in a place
of its own, so that what a save loses names itself.

`probes.tsv` is made by notes/experiments/fidelity-corpus/probes_from_schema.py.
"""

from __future__ import annotations

import base64
import colorsys
import functools
import posixpath
import re
import zipfile
from dataclasses import dataclass, field
from pathlib import Path
from typing import TYPE_CHECKING, NamedTuple
from xml.etree import ElementTree as ET

from libera import payload
from libera.host import apps, carrying, convert, session

if TYPE_CHECKING:
    from collections.abc import Callable, Iterable

HERE = Path(__file__).parent
SPACES = {
    "w": "http://schemas.openxmlformats.org/wordprocessingml/2006/main",
    "x": "http://schemas.openxmlformats.org/spreadsheetml/2006/main",
    "p": "http://schemas.openxmlformats.org/presentationml/2006/main",
    "a": "http://schemas.openxmlformats.org/drawingml/2006/main",
    "r": "http://schemas.openxmlformats.org/officeDocument/2006/relationships",
    "m": "http://schemas.openxmlformats.org/officeDocument/2006/math",
    "c": "http://schemas.openxmlformats.org/drawingml/2006/chart",
    "wp": "http://schemas.openxmlformats.org/drawingml/2006/wordprocessingDrawing",
}
DECLARED = " ".join(f'xmlns:{k}="{v}"' for k, v in SPACES.items())


def _parse(data: bytes | str) -> ET.Element:
    return ET.fromstring(data)


def q(name: str) -> str:
    prefix, _, local = name.rpartition(":")
    return f"{{{SPACES[prefix]}}}{local}" if prefix else local


@dataclass(frozen=True)
class Probe:
    host: str
    xml: str

    @property
    def element(self) -> ET.Element:
        return _parse(f"<h {DECLARED}>{self.xml}</h>")[0]


def listed() -> list[Probe]:
    lines = (HERE / "probes.tsv").read_text(encoding="utf-8").splitlines()
    found = [Probe(*line.split("\t", 1)) for line in lines]
    return [p for p in found if len(p.element) or p.element.attrib]


# What is there of a probe -------------------------------------------------


# The same under another name: those of the two versions of the standard.
ALIASES = {
    "start": "left",
    "end": "right",
    "startChars": "leftChars",
    "endChars": "rightChars",
}
VALUES = {
    "start": "left", "end": "right", "true": "1", "on": "1", "false": "0", "off": "0",
    "tb": "lrtb", "rl": "tbrl", "lr": "btlr", "tbv": "lrtbv", "rlv": "tbrlv", "lrv": "tblrv",
}  # fmt: skip


def _same(a: str | None, b: str | None) -> bool:
    if a == b:
        return True
    if a is None or b is None:
        return False
    a, b = VALUES.get(a.lower(), a.lower()), VALUES.get(b.lower(), b.lower())
    try:
        return a == b or abs(float(a) - float(b)) < 1e-6 * max(1, abs(float(a)))
    except ValueError:
        return False


def _local(name: str) -> str:
    local = name.rsplit("}", maxsplit=1)[-1]
    return ALIASES.get(local, local)


def _rgb(color: ET.Element) -> list[float] | None:
    """A colour said as light, or as hue, saturation and luminance: what it is
    in the red, green and blue it is written back as."""

    def of_one(name: str) -> float:
        return float(color.get(name, "0")) / 100000

    match _local(color.tag):
        case "scrgbClr":
            linear = [of_one(name) for name in "rgb"]
            return [
                255 * (12.92 * v if v <= 0.0031308 else 1.055 * v ** (1 / 2.4) - 0.055)
                for v in linear
            ]
        case "hslClr":
            hue = float(color.get("hue", "0")) / 21600000
            return [
                255 * v for v in colorsys.hls_to_rgb(hue, of_one("lum"), of_one("sat"))
            ]
        case "srgbClr":
            text = color.get("val", "")
            return [int(text[i : i + 2], 16) for i in (0, 2, 4)]
    return None


def _is_color(wanted: ET.Element, found: ET.Element) -> bool:
    a, b = _rgb(wanted), _rgb(found)
    return (
        a is not None
        and b is not None
        and all(abs(x - y) <= 1 for x, y in zip(a, b, strict=True))
    )


def missing(wanted: ET.Element, found: ET.Element, path: str = "") -> str | None:
    """What `found` has not of `wanted`, the first of it; None if all is there.
    Under any namespace: Excel 2010's validations are validations."""
    has_of = {_local(name): value for name, value in found.attrib.items()}
    for name, value in wanted.attrib.items():
        local = _local(name)
        if name.startswith(f"{{{SPACES['r']}}}"):  # it refers, to what is another's id
            if not found.get(name):
                return f"{path}@{local}"
            continue
        has = has_of.get(local)
        if has is None:  # an attribute may have become an element
            has = next((c.text for c in found if _local(c.tag) == local), None)
        if has is None and local == "val" and value == "1":
            continue  # an element that is there is on
        if not _same(value, has):
            return f"{path}@{local}={value}" + (f" is {has}" if has is not None else "")
    if (
        not len(wanted)
        and (wanted.text or "").strip()
        and not _same(wanted.text, "".join(found.itertext()))
    ):
        return f"{path} text"
    for child in wanted:
        local = _local(child.tag)
        at = f"{path}/{local}"
        if _rgb(child) and any(_is_color(child, c) for c in found):
            continue
        tries = [
            missing(child, c, at)
            for c in found.iter()
            if c is not found and _local(c.tag) == local
        ]
        if not tries:
            return at
        if None not in tries:
            return max((t for t in tries if t), key=len)
    return None


# Word ----------------------------------------------------------------------

Hosted = tuple[int, Probe]


def mark(i: int) -> str:
    return f"P{i}P"


def _run(i: int) -> str:
    return f"<w:r><w:t>{mark(i)}</w:t></w:r>"


INSTRUCTION, TITLE = 'w:instr="text"', 'w:instr=" TITLE "'
PICTURE = (
    '<a:graphic><a:graphicData uri="http://schemas.openxmlformats.org/drawingml/2006/picture">'
    '<pic:pic xmlns:pic="http://schemas.openxmlformats.org/drawingml/2006/picture"><pic:nvPicPr>'
    '<pic:cNvPr id="0" name="p"/><pic:cNvPicPr/></pic:nvPicPr><pic:blipFill><a:blip'
    ' r:embed="rIdImage"/><a:stretch><a:fillRect/></a:stretch></pic:blipFill><pic:spPr><a:xfrm>'
    '<a:off x="0" y="0"/><a:ext cx="254000" cy="254000"/></a:xfrm><a:prstGeom prst="rect">'
    "<a:avLst/></a:prstGeom></pic:spPr></pic:pic></a:graphicData></a:graphic>"
)


def _with(xml: str, attribute: str, value: str) -> str:
    """The element with an attribute, if it has it not."""
    if attribute in xml:
        return xml
    return re.sub(r"^(<[\w:]+)", rf'\1{attribute}"{value}"', xml)


def _around(xml: str, inside: str) -> str:
    name = re.match(r"<([\w:]+)", xml)
    assert name is not None
    xml = re.sub(r"/>$", f"></{name[1]}>", xml)
    return xml.replace(f"</{name[1]}>", f"{inside}</{name[1]}>")


def _numbered(xml: str, i: int) -> str:
    xml = re.sub(r'(<w:\w+\b[^>]*?)\bw:id="7"', rf'\1w:id="{i}"', xml, count=1)
    return re.sub(r'w:name="[^"]*"', f'w:name="{mark(i)}"', xml, count=1)


def _pictured(xml: str, i: int) -> str:
    xml = re.sub(r"<a:graphic>.*</a:graphic>", PICTURE, xml)
    return re.sub(r'(<wp:docPr id=)"7"', rf'\1"{i + 1}"', xml)


TABLE = (
    "<w:tbl>{}<w:tblGrid><w:gridCol w:w='2000'/></w:tblGrid><w:tr>{}<w:tc>{}"
    "<w:p>{}</w:p></w:tc></w:tr></w:tbl><w:p/>"
)
WORD: dict[str, Callable[[int, str], str]] = {
    "paragraph": lambda i, x: f"<w:p>{x}{_run(i)}</w:p>",
    "run": lambda i, x: f"<w:p><w:r>{x}<w:t>{mark(i)}</w:t></w:r></w:p>",
    "section": lambda i, x: f"<w:p><w:pPr>{x}</w:pPr>{_run(i)}</w:p>",
    "table": lambda i, x: TABLE.format(x, "", "", _run(i)),
    "row": lambda i, x: TABLE.format("<w:tblPr/>", x, "", _run(i)),
    "cell": lambda i, x: TABLE.format("<w:tblPr/>", "", x, _run(i)),
    "control": lambda i, x: (
        f"<w:sdt>{x}<w:sdtContent><w:p>{_run(i)}</w:p></w:sdtContent></w:sdt>"
    ),
    "inside": lambda i, x: f"<w:p>{x}{_run(i)}</w:p>",
    "level": lambda i, _xml: (
        f'<w:p><w:pPr><w:numPr><w:ilvl w:val="0"/><w:numId w:val="{i + 1}"/></w:numPr>'
        f"</w:pPr>{_run(i)}</w:p>"
    ),
    "style": lambda i, _xml: f"<w:p>{_run(i)}</w:p>",
    "hyperlink": lambda i, x: (
        f"<w:p>{_around(_with(x, ' w:anchor=', 'here'), _run(i))}</w:p>"
    ),
    "field": lambda i, x: (
        f"<w:p>{_around(x.replace(INSTRUCTION, TITLE), _run(i))}</w:p>"
    ),
    "mark": lambda i, x: (
        f"<w:p>{_numbered(x, i)}{_run(i)}<w:bookmarkEnd w:id='{i}'/></w:p>"
    ),
    "inline": lambda i, x: (
        f"<w:p>{_run(i)}<w:r><w:drawing>{_pictured(x, i)}</w:drawing></w:r></w:p>"
    ),
    "anchor": lambda i, x: (
        f"<w:p>{_run(i)}<w:r><w:drawing>{_pictured(x, i)}</w:drawing></w:r></w:p>"
    ),
    "comment": lambda i, _xml: (
        f"<w:p><w:commentRangeStart w:id='{i}'/>{_run(i)}<w:commentRangeEnd w:id='{i}'/>"
        f"<w:r><w:commentReference w:id='{i}'/></w:r></w:p>"
    ),
}
# Of those, where it is in the paragraph, under its own name.
WITHIN = {"hyperlink", "mark", "inline", "anchor"}
# From the text of a probe, up to the element its host is.
UP = {
    "paragraph": "w:p", "run": "w:r", "section": "w:p", "table": "w:tbl",
    "row": "w:tr", "cell": "w:tc", "control": "w:sdt", "inside": "w:p",
}  # fmt: skip


def _style(i: int, xml: str) -> str:
    kind = "table" if re.search(r"<w:(tbl|tr|tc)", xml) else "paragraph"
    head = f'<w:style w:styleId="{mark(i)}"'
    if " w:type=" not in xml.split(">", 1)[0]:
        head += f' w:type="{kind}"'
    xml = re.sub(r' w:styleId="[^"]*"', "", xml)
    xml = re.sub(r"<w:name\b[^>]*/>", "", xml).replace("<w:style", head, 1)
    xml = re.sub(r"^(<w:style[^>]*)/>$", r"\1></w:style>", xml)
    return re.sub(r"^(<w:style[^>]*>)", rf'\1<w:name w:val="{mark(i)}"/>', xml)


def _parents(root: ET.Element) -> dict[ET.Element, ET.Element]:
    return {child: parent for parent in root.iter() for child in parent}


def _blank(app: apps.App) -> dict[str, bytes]:
    source = payload.resolve().root / "empty" / app.blank
    with zipfile.ZipFile(source) as z:
        return {n: z.read(n) for n in z.namelist() if not n.endswith("/")}


OFFICE = "application/vnd.openxmlformats-officedocument"
WORDPROCESSING = f"{OFFICE}.wordprocessingml"
IMAGE = base64.b64decode(
    "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mNk+M9QDwADhgGAWjR9awAAAABJRU5ErkJggg=="
)


class Hung(NamedTuple):
    """What hangs off a part: a picture has no content type of its own."""

    link: str
    kind: str
    target: str
    data: bytes = b""
    content_type: str = ""


def _related(parts: dict[str, bytes], of: str, hung: Hung) -> None:
    """A part, and the link to it from another."""
    link, kind, target, data, content_type = hung
    folder, _, name = of.rpartition("/")
    parts[posixpath.normpath(f"{folder}/{target}")] = data
    rels = f"{folder}/_rels/{name}.rels"
    space = "http://schemas.openxmlformats.org/package/2006/relationships"
    old = parts.get(rels, f'<Relationships xmlns="{space}"></Relationships>'.encode())
    text = old.decode().replace(
        '<Relationships xmlns="' + space + '"/>',
        f'<Relationships xmlns="{space}"></Relationships>',
    )
    mode = ' TargetMode="External"' if "://" in target else ""
    parts[rels] = text.replace(
        "</Relationships>",
        f'<Relationship Id="{link}" Type="{SPACES["r"]}/{kind}" Target="{target}"{mode}/>'
        "</Relationships>",
    ).encode()
    if mode:
        del parts[posixpath.normpath(f"{folder}/{target}")]
    types = parts["[Content_Types].xml"].decode()
    if content_type:
        part = posixpath.normpath(f"/{folder}/{target}")
        types = types.replace(
            "</Types>",
            f'<Override PartName="{part}" ContentType="{content_type}"/></Types>',
        )
    elif not mode and 'Extension="png"' not in types:
        types = re.sub(
            r"(<Types[^>]*>)",
            r'\1<Default Extension="png" ContentType="image/png"/>',
            types,
        )
    parts["[Content_Types].xml"] = types.encode()


def _write(path: Path, parts: dict[str, bytes]) -> Path:
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as z:
        for name, data in parts.items():
            z.writestr(name, data)
    return path


def word(path: Path, probes: Iterable[Hosted]) -> Path:
    probes = list(probes)
    parts = _blank(apps.WORDS)
    body = "".join(WORD[p.host](i, p.xml) for i, p in probes)
    document = parts["word/document.xml"].decode()
    document, n = re.subn(
        r"<w:body>.*(<w:sectPr)",
        lambda m: "<w:body>" + body + m[1],
        document,
        flags=re.DOTALL,
    )
    assert n == 1
    parts["word/document.xml"] = document.encode()
    styles = "".join(_style(i, p.xml) for i, p in probes if p.host == "style")
    parts["word/styles.xml"] = (
        parts["word/styles.xml"].decode().replace("</w:styles>", styles + "</w:styles>")
    ).encode()
    _related(
        parts, "word/document.xml", Hung("rIdImage", "image", "media/probe.png", IMAGE)
    )
    comments = "".join(
        _around(_numbered(p.xml, i), f"<w:p>{_run(i)}</w:p>")
        for i, p in probes
        if p.host == "comment"
    )
    if comments:
        _related(
            parts, "word/document.xml", Hung("rIdComments", "comments", "comments.xml",
            f"<w:comments {DECLARED}>{comments}</w:comments>".encode(),
            f"{WORDPROCESSING}.comments+xml",
        ))  # fmt: skip
    levels = [(i, p) for i, p in probes if p.host == "level"]
    if levels:
        numbering = "".join(
            f'<w:abstractNum w:abstractNumId="{i + 1}">{p.xml}</w:abstractNum>'
            for i, p in levels
        ) + "".join(
            f'<w:num w:numId="{i + 1}"><w:abstractNumId w:val="{i + 1}"/></w:num>'
            for i, p in levels
        )
        parts["word/numbering.xml"] = (
            f"<w:numbering {DECLARED}>{numbering}</w:numbering>".encode()
        )
        if "word/numbering.xml" not in _blank(apps.WORDS):
            _related(
                parts, "word/document.xml", Hung("rIdNumbering", "numbering", "numbering.xml",
                parts["word/numbering.xml"], f"{WORDPROCESSING}.numbering+xml",
            ))  # fmt: skip
    return _write(path, parts)


# What the document gives of itself.
OWN_NAMES = {
    "bookmarkStart": ("w:id", "w:name"), "comment": ("w:id",), "docPr": ("id",),
    "cNvPr": ("id", "name"), "table": ("id", "name", "displayName", "ref"),
    "tableColumn": ("id",), "definedName": ("name",),
}  # fmt: skip


def _field(paragraph: ET.Element, wanted: ET.Element) -> ET.Element | None:
    """A simple field may have become one in pieces."""
    wanted.attrib.pop(q("w:instr"), None)
    simple = paragraph.find(q("w:fldSimple"))
    return next(paragraph.iter(q("w:fldChar")), None) if simple is None else simple


def _in_place(host: str, at: ET.Element, wanted: ET.Element) -> ET.Element | None:
    if host in WITHIN:
        for graphic in wanted.findall(q("a:graphic")):
            wanted.remove(graphic)
        return next(at.iter(wanted.tag), None)
    if host == "inside":
        return at
    if host == "section":
        return at.find(f"{q('w:pPr')}/{wanted.tag}")
    return at.find(wanted.tag)


def _part(z: zipfile.ZipFile, name: str) -> ET.Element:
    return _parse(z.read(name)) if name in z.namelist() else ET.Element("none")


def _lists(numbering: ET.Element) -> dict[str | None, ET.Element | None]:
    """Of each list, what it is one of."""
    abstract = {
        a.get(q("w:abstractNumId")): a for a in numbering.iter(q("w:abstractNum"))
    }
    return {
        num.get(q("w:numId")): abstract.get(link.get(q("w:val")))
        for num in numbering.iter(q("w:num"))
        for link in num.findall(q("w:abstractNumId"))
    }


def read_word(path: Path, probes: Iterable[Hosted]) -> dict[int, str | None]:
    with zipfile.ZipFile(path) as z:
        root = _parse(z.read("word/document.xml"))
        comments = list(_part(z, "word/comments.xml"))
        styles = _part(z, "word/styles.xml")
        numbers = _lists(_part(z, "word/numbering.xml"))
    up = _parents(root)
    texts = {t.text: t for t in root.iter(q("w:t")) if t.text}
    by_name = {
        name.get(q("w:val")): s
        for s in styles.iter(q("w:style"))
        for name in s.findall(q("w:name"))
    }
    found: dict[int, str | None] = {}
    for i, p in probes:
        wanted = p.element
        if p.host == "style":
            style = by_name.get(mark(i))
            wanted.attrib.pop(q("w:styleId"), None)
            for name in wanted.findall(q("w:name")):
                wanted.remove(name)
            found[i] = "(gone)" if style is None else missing(wanted, style)
            continue
        text = texts.get(mark(i))
        if text is None:
            found[i] = "(the text is gone)"
            continue
        at = text
        target = UP.get(p.host, "w:p")
        while at.tag != q(target) and at in up:
            at = up[at]
        for e in wanted.iter():
            for name in OWN_NAMES.get(_local(e.tag), ()):
                e.attrib.pop(q(name), None)
        if p.host == "comment":
            host = next((c for c in comments if mark(i) in "".join(c.itertext())), None)
        elif p.host == "field":
            host = _field(at, wanted)
        elif p.host == "level":
            number = at.find(f"{q('w:pPr')}/{q('w:numPr')}/{q('w:numId')}")
            level = None if number is None else numbers.get(number.get(q("w:val")))
            host = None if level is None else level.find(q("w:lvl"))
        else:
            host = _in_place(p.host, at, wanted)
        found[i] = "(gone)" if host is None else missing(wanted, host)
    return found


# PowerPoint ------------------------------------------------------------------

GEOMETRY = '<a:prstGeom prst="rect"><a:avLst/></a:prstGeom>'


def _shape(i: int, sp: str = f"<p:spPr>{GEOMETRY}</p:spPr>", body: str = "<a:bodyPr/>",
           p: str = "", r: str = "<a:rPr/>") -> str:  # fmt: skip
    return (
        f'<p:sp><p:nvSpPr><p:cNvPr id="{i + 10}" name="{mark(i)}"/><p:cNvSpPr/><p:nvPr/>'
        f"</p:nvSpPr>{sp}<p:txBody>{body}<a:lstStyle/><a:p>{p}<a:r>{r}<a:t>text</a:t>"
        "</a:r></a:p></p:txBody></p:sp>"
    )


def _grid(i: int, table: str = "<a:tblPr/>", cell: str = "<a:tcPr/>") -> str:
    return (
        f'<p:graphicFrame><p:nvGraphicFramePr><p:cNvPr id="{i + 10}" name="{mark(i)}"/>'
        "<p:cNvGraphicFramePr/><p:nvPr/></p:nvGraphicFramePr><p:xfrm><a:off x='0' y='0'/>"
        "<a:ext cx='900000' cy='370840'/></p:xfrm><a:graphic><a:graphicData"
        f' uri="http://schemas.openxmlformats.org/drawingml/2006/table"><a:tbl>{table}'
        '<a:tblGrid><a:gridCol w="900000"/></a:tblGrid><a:tr h="370840"><a:tc><a:txBody>'
        f"<a:bodyPr/><a:lstStyle/><a:p/></a:txBody>{cell}</a:tc></a:tr></a:tbl>"
        "</a:graphicData></a:graphic></p:graphicFrame>"
    )


NEXT = "ppaction://hlinkshowjump?jump=nextslide"


def _linked(xml: str) -> str:
    """Links that lead somewhere."""
    xml = re.sub(r"(<a:hlink\w+)(?![^>]*r:id)", r'\1 r:id="rIdLink"', xml)
    return xml.replace('r:id="text"', 'r:id="rIdLink"').replace(
        'action="text"', f'action="{NEXT}"'
    )


def _embedded(xml: str) -> str:
    xml = xml.replace('r:embed="text"', 'r:embed="rIdImage"')
    if "<a:blip" not in xml:
        xml = re.sub(r"^(<p:blipFill[^>]*?)/>$", r"\1></p:blipFill>", xml)
        return re.sub(r"^(<p:blipFill[^>]*>)", r'\1<a:blip r:embed="rIdImage"/>', xml)
    return re.sub(r"<a:blip(?![^>]*r:embed)", '<a:blip r:embed="rIdImage"', xml)


SLIDE_SHAPES: dict[str, Callable[[int, str], str]] = {
    "shape": lambda i, x: _shape(i, sp=x),
    "body": lambda i, x: _shape(i, body=x),
    "text": lambda i, x: _shape(i, p=x),
    "letters": lambda i, x: _shape(i, r=x),
    "grid": lambda i, x: _grid(i, table=x),
    "box": lambda i, x: _grid(i, cell=x),
    "link": lambda i, x: _shape(i, r=f"<a:rPr>{_linked(x)}</a:rPr>"),
    "named": lambda i, x: _shape(i).replace(
        f'<p:cNvPr id="{i + 10}" name="{mark(i)}"/>',
        _linked(x).replace('id="7" name="text"', f'id="{i + 10}" name="{mark(i)}"'),
    ),
    "image": lambda i, x: (
        f'<p:pic><p:nvPicPr><p:cNvPr id="{i + 10}" name="{mark(i)}"/><p:cNvPicPr/><p:nvPr/>'
        f"</p:nvPicPr>{_embedded(x)}<p:spPr>{GEOMETRY}</p:spPr></p:pic>"
    ),
    "chart": lambda i, _xml: (
        f'<p:graphicFrame><p:nvGraphicFramePr><p:cNvPr id="{i + 10}" name="{mark(i)}"/>'
        "<p:cNvGraphicFramePr/><p:nvPr/></p:nvGraphicFramePr><p:xfrm><a:off x='0' y='0'/>"
        "<a:ext cx='900000' cy='900000'/></p:xfrm><a:graphic><a:graphicData"
        f' uri="{SPACES["c"]}"><c:chart r:id="rIdChart{i}"/></a:graphicData></a:graphic>'
        "</p:graphicFrame>"
    ),
}
TREE = (
    '<p:spTree><p:nvGrpSpPr><p:cNvPr id="1" name=""/><p:cNvGrpSpPr/><p:nvPr/></p:nvGrpSpPr>'
    "<p:grpSpPr/>{}</p:spTree>"
)


def slides(path: Path, probes: Iterable[Hosted]) -> Path:
    """The shapes of all the probes on one slide; one slide for each of those
    that are a slide's own."""
    probes = list(probes)
    parts = _blank(apps.SLIDES)
    shapes = "".join(
        SLIDE_SHAPES[p.host](i, p.xml) for i, p in probes if p.host in SLIDE_SHAPES
    )
    own = [(i, p) for i, p in probes if p.host not in SLIDE_SHAPES]
    made = [("", TREE.format(shapes), "")]
    for i, p in own:
        tree = TREE.format(_shape(i))
        back = f"<p:bg>{p.xml}</p:bg>" if p.host == "background" else ""
        made.append((back, tree, p.xml if p.host == "transition" else ""))
    rels = parts["ppt/slides/_rels/slide1.xml.rels"]
    first = "ppt/slides/slide1.xml"
    _related(parts, first, Hung("rIdImage", "image", "../media/probe.png", IMAGE))
    _related(parts, first, Hung("rIdLink", "hyperlink", "https://example.org/"))
    for i, p in probes:
        if p.host == "chart":
            xml = p.xml.replace("<c:chartSpace", f"<c:chartSpace {DECLARED}", 1)
            _related(
                parts, first, Hung(f"rIdChart{i}", "chart", f"../charts/probe{i}.xml",
                xml.encode(), f"{OFFICE}.drawingml.chart+xml",
            ))  # fmt: skip
    ids = re.findall(
        r'<p:sldId [^>]*id="(\d+)"', parts["ppt/presentation.xml"].decode()
    )
    listing, links, types = "", "", ""
    for n, (back, tree, after) in enumerate(made, 1):
        parts[f"ppt/slides/slide{n}.xml"] = (
            f"<p:sld {DECLARED}><p:cSld>{back}{tree}</p:cSld><p:clrMapOvr>"
            f"<a:masterClrMapping/></p:clrMapOvr>{after}</p:sld>"
        ).encode()
        if n > 1:
            parts[f"ppt/slides/_rels/slide{n}.xml.rels"] = re.sub(
                rb"<Relationship [^>]*notesSlide[^>]*/>", b"", rels
            )
            listing += f'<p:sldId id="{int(ids[0]) + n}" r:id="rIdS{n}"/>'
            links += (
                f'<Relationship Id="rIdS{n}" Type="{SPACES["r"]}/slide"'
                f' Target="slides/slide{n}.xml"/>'
            )
            types += (
                f'<Override PartName="/ppt/slides/slide{n}.xml" ContentType="application/'
                'vnd.openxmlformats-officedocument.presentationml.slide+xml"/>'
            )
    for name, end, text in (
        ("ppt/presentation.xml", "</p:sldIdLst>", listing),
        ("ppt/_rels/presentation.xml.rels", "</Relationships>", links),
        ("[Content_Types].xml", "</Types>", types),
    ):
        old = parts[name].decode()
        assert old.count(end) == 1
        parts[name] = old.replace(end, text + end).encode()
    return _write(path, parts)


def read_slides(path: Path, probes: Iterable[Hosted]) -> dict[int, str | None]:
    by_name: dict[str, tuple[ET.Element, ET.Element]] = {}
    charts: dict[str, ET.Element] = {}
    with zipfile.ZipFile(path) as z:
        for e in _parse(z.read("ppt/slides/_rels/slide1.xml.rels")):
            if e.get("Type", "").endswith("/chart"):
                part = posixpath.normpath(f"ppt/slides/{e.get('Target')}")
                charts[e.get("Id", "")] = _parse(z.read(part))
        for part in z.namelist():
            if re.fullmatch(r"ppt/slides/slide\d+\.xml", part):
                root = _parse(z.read(part))
                for shape in root.iter():
                    for nv in shape.findall(f"*/{q('p:cNvPr')}"):
                        by_name[nv.get("name", "")] = (shape, root)
    found: dict[int, str | None] = {}
    for i, p in probes:
        if mark(i) not in by_name:
            found[i] = "(the shape is gone)"
            continue
        shape, root = by_name[mark(i)]
        wanted = p.element
        for e in wanted.iter():
            for name in OWN_NAMES.get(_local(e.tag), ()):
                e.attrib.pop(name, None)
            if e.get("action") == "text":
                e.set("action", NEXT)
        if p.host == "chart":
            link = next(shape.iter(q("c:chart")), None)
            chart = None if link is None else charts.get(link.get(q("r:id"), ""))
            found[i] = "(gone)" if chart is None else missing(wanted, chart)
            continue
        where = root if p.host in {"background", "transition"} else shape
        host = next(where.iter(wanted.tag), None)
        found[i] = "(gone)" if host is None else missing(wanted, host)
    return found


# Excel -----------------------------------------------------------------------

CELL_PARTS = {"font": "fonts", "fill": "fills", "border": "borders"}


def _bare(xml: str) -> str:
    return re.sub(r"(</?)x:", r"\1", xml)


WITH_A_TABLE = (
    '<sheetData><row r="2"><c r="B2" t="inlineStr"><is><t>text</t></is></c>'
    '<c r="C2" t="inlineStr"><is><t>other</t></is></c></row><row r="3"><c r="B3"><v>1</v>'
    '</c></row></sheetData><tableParts count="1"><tablePart r:id="rIdT"/></tableParts>'
    "</worksheet>"
)


def _table(xml: str, i: int) -> str:
    xml = xml.replace("<table ", f'<table xmlns="{SPACES["x"]}" ', 1)
    xml = xml.replace(
        'id="7" displayName="text"', f'id="{i + 1}" displayName="{mark(i)}"'
    )
    other = '<tableColumn id="8" name="other"/></tableColumns>'
    return xml.replace("</tableColumns>", other)


def cells(path: Path, probes: Iterable[Hosted]) -> Path:
    """A cell for each of those of a cell, in the first sheet, and a sheet for
    each of those of a sheet."""
    probes = list(probes)
    parts = _blank(apps.TABLES)
    lists: dict[str, list[str]] = {
        "fonts": ['<font><sz val="11"/><name val="Calibri"/></font>'],
        "fills": [
            '<fill><patternFill patternType="none"/></fill>',
            '<fill><patternFill patternType="gray125"/></fill>',
        ],
        "borders": ["<border/>"],
        "cellXfs": ['<xf numFmtId="0" fontId="0" fillId="0" borderId="0" xfId="0"/>'],
    }
    rows = ""
    for i, p in probes:
        if p.host == "sheet":
            continue
        ids = {"fontId": 0, "fillId": 0, "borderId": 0}
        inside, apply = "", ""
        if p.host in CELL_PARTS:
            lists[CELL_PARTS[p.host]].append(_bare(p.xml))
            ids[f"{p.host}Id"] = len(lists[CELL_PARTS[p.host]]) - 1
            apply = f' apply{p.host.title()}="1"'
        else:
            inside, apply = _bare(p.xml), f' apply{p.host.title()}="1"'
        attributes = " ".join(f'{k}="{v}"' for k, v in ids.items())
        lists["cellXfs"].append(
            f'<xf numFmtId="0" {attributes} xfId="0"{apply}>{inside}</xf>'
        )
        rows += (
            f'<row r="{i + 1}"><c r="A{i + 1}" s="{len(lists["cellXfs"]) - 1}"'
            f' t="inlineStr"><is><t>{mark(i)}</t></is></c></row>'
        )
    xf = '<xf numFmtId="0" fontId="0" fillId="0" borderId="0"/>'
    parts["xl/styles.xml"] = (
        f'<styleSheet xmlns="{SPACES["x"]}">'
        + "".join(
            f'<{name} count="{len(items)}">{"".join(items)}</{name}>'
            for name, items in list(lists.items())[:3]
        )
        + f'<cellStyleXfs count="1">{xf}</cellStyleXfs><cellXfs'
        f' count="{len(lists["cellXfs"])}">{"".join(lists["cellXfs"])}</cellXfs>'
        '<cellStyles count="1"><cellStyle name="Normal" xfId="0" builtinId="0"/>'
        "</cellStyles></styleSheet>"
    ).encode()
    head = f'<worksheet xmlns="{SPACES["x"]}" xmlns:r="{SPACES["r"]}">'
    sheets = [("cells", f"{head}<sheetData>{rows}</sheetData></worksheet>")]
    for i, p in probes:
        if p.host == "sheet":
            sheets.append((mark(i), _bare(p.xml).replace("<worksheet>", head)))
        elif p.host == "list":
            sheets.append((mark(i), head + WITH_A_TABLE))
    for name in [n for n in parts if n.startswith("xl/worksheets/")]:
        del parts[name]
    for n, (_, xml) in enumerate(sheets, 1):
        parts[f"xl/worksheets/sheet{n}.xml"] = xml.encode()
    place = {name: n for n, (name, _) in enumerate(sheets, 1)}
    for i, p in probes:
        if p.host == "list":
            xml = _table(_bare(p.xml), i)
            _related(
                parts, f"xl/worksheets/sheet{place[mark(i)]}.xml", Hung("rIdT", "table",
                f"../tables/probe{i}.xml", xml.encode(), f"{OFFICE}.spreadsheetml.table+xml",
            ))  # fmt: skip
    names = "".join(
        _around(
            _bare(p.xml).replace('name="text"', f'name="{mark(i)}"', 1), "cells!$A$1"
        )
        for i, p in probes
        if p.host == "name"
    )
    listing = "".join(
        f'<sheet name="{name}" sheetId="{n}" r:id="rIdW{n}"/>'
        for n, (name, _) in enumerate(sheets, 1)
    )
    book = parts["xl/workbook.xml"].decode()
    listing = f"<sheets>{listing}</sheets>"
    if names:
        book = re.sub(r"<definedNames>.*</definedNames>", "", book, flags=re.DOTALL)
        listing += f"<definedNames>{names}</definedNames>"
    parts["xl/workbook.xml"] = re.sub(
        r"<sheets>.*</sheets>", lambda _: listing, book, flags=re.DOTALL
    ).encode()
    links = "".join(
        f'<Relationship Id="rIdW{n}" Type="{SPACES["r"]}/worksheet"'
        f' Target="worksheets/sheet{n}.xml"/>'
        for n in range(1, len(sheets) + 1)
    )
    rels = parts["xl/_rels/workbook.xml.rels"].decode()
    rels = re.sub(r"<Relationship [^>]*/worksheet\"[^>]*/>", "", rels)
    parts["xl/_rels/workbook.xml.rels"] = rels.replace(
        "</Relationships>", links + "</Relationships>"
    ).encode()
    kind = "application/vnd.openxmlformats-officedocument.spreadsheetml.worksheet+xml"
    types = re.sub(
        r"<Override [^>]*worksheets/[^>]*/>", "", parts["[Content_Types].xml"].decode()
    )
    parts["[Content_Types].xml"] = types.replace(
        "</Types>",
        "".join(
            f'<Override PartName="/xl/worksheets/sheet{n}.xml" ContentType="{kind}"/>'
            for n in range(1, len(sheets) + 1)
        )
        + "</Types>",
    ).encode()
    return _write(path, parts)


def _child(element: ET.Element, name: str) -> ET.Element:
    found = element.find(q(name))
    assert found is not None
    return found


def read_cells(path: Path, probes: Iterable[Hosted]) -> dict[int, str | None]:
    with zipfile.ZipFile(path) as z:
        parts = {
            n: _parse(z.read(n)) for n in z.namelist() if n.endswith((".xml", ".rels"))
        }
    targets = {
        e.get("Id"): e.get("Target", "").removeprefix("/xl/")
        for e in parts["xl/_rels/workbook.xml.rels"]
    }
    sheets = {
        s.get("name"): parts[f"xl/{targets[s.get(q('r:id'))]}"]
        for s in parts["xl/workbook.xml"].iter(q("x:sheet"))
    }
    tables = {e.get("displayName"): e for n, e in parts.items() if "/tables/" in n}
    defined = {
        e.get("name"): e for e in parts["xl/workbook.xml"].iter(q("x:definedName"))
    }
    styles = parts["xl/styles.xml"]
    formats = list(_child(styles, "x:cellXfs"))
    of_cell = {c.get("r"): c for c in sheets["cells"].iter(q("x:c"))}
    found: dict[int, str | None] = {}
    for i, p in probes:
        wanted = p.element
        host: ET.Element | None
        for e in wanted.iter():
            for name in OWN_NAMES.get(_local(e.tag), ()):
                e.attrib.pop(name, None)
        if p.host == "sheet":
            host = sheets.get(mark(i))
        elif p.host == "list":
            host = tables.get(mark(i))
        elif p.host == "name":
            host = defined.get(mark(i))
        else:
            cell = of_cell.get(f"A{i + 1}")
            xf = None if cell is None else formats[int(cell.get("s", "0"))]
            if xf is None:
                host = None
            elif p.host in CELL_PARTS:
                items = _child(styles, f"x:{CELL_PARTS[p.host]}")
                host = list(items)[int(xf.get(f"{p.host}Id", "0"))]
            else:
                host = xf.find(wanted.tag)
        found[i] = "(gone)" if host is None else missing(wanted, host)
    return found


# What is the same ------------------------------------------------------------


def only_in_name(probe: Probe, what: str) -> bool:
    """Whether what is missing is listed as no loss, in probes_same.tsv."""
    return any(
        re.fullmatch(host, probe.host)
        and re.fullmatch(xml, probe.xml)
        and re.fullmatch(lost, what)
        for host, xml, lost in _same_listed()
    )


@functools.cache
def _same_listed() -> list[tuple[str, str, str]]:
    lines = (HERE / "probes_same.tsv").read_text(encoding="utf-8").splitlines()
    fields = [line.split("\t") for line in lines if not line.startswith("#")]
    return [(host.lstrip("^"), xml, lost) for host, xml, lost, _why in fields]


# One document each -----------------------------------------------------------


def apart(probes: Iterable[Hosted]) -> list[list[Hosted]]:
    """In as few documents as hold no two of one element."""
    piles: list[dict[tuple[str, ...], Hosted]] = []
    for i, p in probes:
        element = p.element
        if p.host == "setting":
            element = element[0]
        key = (element.tag,)
        if _local(element.tag) == "compat" and len(element):
            key += (element[0].tag,)  # it takes one of each
        pile = next((held for held in piles if key not in held), None)
        if pile is None:
            piles.append(pile := {})
        pile[key] = (i, p)
    return [list(pile.values()) for pile in piles]


def settings(path: Path, probes: Iterable[Hosted]) -> Path:
    parts = _blank(apps.WORDS)
    root = _parse(parts["word/settings.xml"])
    for _, p in probes:
        for child in p.element:
            there = root.find(child.tag)
            if (
                there is not None
                and len(child)
                and len(there)
                and _local(child.tag) == "compat"
            ):
                there.extend(child)
                continue
            if there is not None:
                root.remove(there)
            root.append(child)
    for prefix in "wm":  # core knows them by their prefixes
        ET.register_namespace(prefix, SPACES[prefix])
    parts["word/settings.xml"] = ET.tostring(root)
    return _write(path, parts)


def read_settings(path: Path, probes: Iterable[Hosted]) -> dict[int, str | None]:
    with zipfile.ZipFile(path) as z:
        root = _parse(z.read("word/settings.xml"))
    return {i: missing(p.element, root) for i, p in probes}


def book(path: Path, probes: Iterable[Hosted]) -> Path:
    parts = _blank(apps.TABLES)
    root = _parse(parts["xl/workbook.xml"])
    for _, p in probes:
        element = p.element
        for there in root.findall(element.tag):
            root.remove(there)
        for views in root.findall(q("x:bookViews")):
            if _local(element.tag) == "workbookView":
                views.clear()
                views.append(element)
                break
        else:
            root.append(element)
    order = (
        "fileVersion", "fileSharing", "workbookPr", "workbookProtection", "bookViews",
        "sheets", "definedNames", "calcPr",
    )  # fmt: skip
    root[:] = sorted(root, key=lambda e: (*order, _local(e.tag)).index(_local(e.tag)))
    text = ET.tostring(root, encoding="unicode", default_namespace=None)
    prefix = re.search(rf'xmlns:(\w+)="{SPACES["x"]}"', text)
    if prefix is not None:
        text = text.replace(f"xmlns:{prefix[1]}=", "xmlns=").replace(
            f"{prefix[1]}:", ""
        )
    parts["xl/workbook.xml"] = text.encode()
    return _write(path, parts)


def read_book(path: Path, probes: Iterable[Hosted]) -> dict[int, str | None]:
    with zipfile.ZipFile(path) as z:
        root = _parse(z.read("xl/workbook.xml"))
    found: dict[int, str | None] = {}
    for i, p in probes:
        host = next(root.iter(p.element.tag), None)
        found[i] = "(gone)" if host is None else missing(p.element, host)
    return found


# A save ----------------------------------------------------------------------


@dataclass(frozen=True)
class Kind:
    app: apps.App
    extension: str
    hosts: frozenset[str]
    build: Callable[[Path, Iterable[Hosted]], Path]
    read: Callable[[Path, Iterable[Hosted]], dict[int, str | None]]
    at_once: int = field(default=400)
    # How many documents' worth of them there may be, each apart from the others.
    piles: Callable[[Iterable[Hosted]], list[list[Hosted]]] | None = None

    def together(self, probes: list[Hosted]) -> list[list[Hosted]]:
        if self.piles:
            return self.piles(probes)
        return [
            probes[n : n + self.at_once] for n in range(0, len(probes), self.at_once)
        ]


KINDS = {
    "settings": Kind(
        apps.WORDS, "docx", frozenset({"setting"}), settings, read_settings, piles=apart
    ),
    "book": Kind(apps.TABLES, "xlsx", frozenset({"book"}), book, read_book, piles=apart),
    "word": Kind(apps.WORDS, "docx", frozenset(WORD), word, read_word),
    "slides": Kind(
        apps.SLIDES, "pptx",
        frozenset({*SLIDE_SHAPES, "background", "transition"}), slides, read_slides,
    ),
    "cells": Kind(
        apps.TABLES, "xlsx",
        frozenset({*CELL_PARTS, "alignment", "protection", "sheet", "list", "name"}), cells, read_cells,
    ),
}  # fmt: skip


def saved(kind: Kind, document: Path, work: Path) -> Path:
    """As an edited document is saved, with no edit in it."""
    made = session.Session(
        payload=payload.resolve().root, work=work, document=document, app=kind.app
    )
    session.configure(made)
    convert.convert_to_editor_bin(made, document)
    # What the editor keeps of what is edited: the rest is merged with the file.
    for opened in made.doc.glob("opened.*"):
        opened.unlink()
    (made.doc / "changes").mkdir(exist_ok=True)
    (made.doc / "changes" / "changes0.json").write_text("[]")
    out = work / f"out.{kind.extension}"
    convert.export(made, out, kind.app.ids_by_ext[kind.extension], None)
    carrying.carry_over(document, out)
    return out


def lost(kind: Kind, probes: list[Hosted], work: Path) -> dict[int, str]:
    """What a save loses of each probe. A document that does not save is cut in
    two until one probe is found that stops it."""
    work.mkdir(parents=True, exist_ok=True)
    document = kind.build(work / f"probes.{kind.extension}", probes)
    try:
        out = saved(kind, document, work / "session")
        found = kind.read(out, probes)
    except (
        convert.ConversionError,
        ET.ParseError,
        KeyError,
        FileNotFoundError,
    ) as error:
        if len(probes) == 1:
            return {probes[0][0]: f"(does not save: {type(error).__name__})"}
        half = len(probes) // 2
        return lost(kind, probes[:half], work / "a") | lost(
            kind, probes[half:], work / "b"
        )
    return {i: what for i, what in found.items() if what is not None}
