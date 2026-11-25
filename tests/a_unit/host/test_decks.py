"""The merge of a deck's save with the file that was opened."""

from __future__ import annotations

import io
import posixpath
import re
import zipfile

import pytest

from libera.host import decks, packages
from libera.host.packages import OFFICE, RELS, TYPES

P = "http://schemas.openxmlformats.org/presentationml/2006/main"
A = "http://schemas.openxmlformats.org/drawingml/2006/main"
SPACES = f'xmlns:p="{P}" xmlns:a="{A}" xmlns:r="{OFFICE}"'


def rels(*links: tuple[str, str, str]) -> str:
    said = "".join(
        f'<Relationship Id="{i}" Type="{OFFICE}/{kind}" Target="{target}"/>'
        for i, kind, target in links
    )
    return f'<Relationships xmlns="{RELS}">{said}</Relationships>'


def shape(number: int, name: str, text: str, more: str = "") -> str:
    return (
        f'<p:sp><p:nvSpPr><p:cNvPr id="{number}" name="{name}"/><p:nvPr>{more}</p:nvPr>'
        f"</p:nvSpPr><p:txBody><a:p><a:r><a:t>{text}</a:t></a:r></a:p></p:txBody></p:sp>"
    )


def slide(*shapes: str, after: str = "", spaces: str = "") -> str:
    return (
        f'<p:sld {SPACES}{spaces}><p:cSld><p:spTree><p:nvGrpSpPr><p:cNvPr id="1" name=""/>'
        f"</p:nvGrpSpPr><p:grpSpPr/>{''.join(shapes)}</p:spTree></p:cSld>{after}</p:sld>"
    )


def deck(*slides: str, links: dict[int, list] | None = None, **more: str) -> io.BytesIO:
    """Slides 1, 2… and, by the number of one, what else it is linked to."""
    links = links or {}
    parts = {
        "_rels/.rels": rels(("r", "officeDocument", "ppt/presentation.xml")),
        "ppt/presentation.xml": f"<p:presentation {SPACES}><p:sldIdLst>"
        + "".join(
            f'<p:sldId id="{256 + i}" r:id="s{i}"/>' for i in range(1, len(slides) + 1)
        )
        + "</p:sldIdLst></p:presentation>",
        "ppt/_rels/presentation.xml.rels": rels(
            *(
                (f"s{i}", "slide", f"slides/slide{i}.xml")
                for i in range(1, len(slides) + 1)
            )
        ),
        "ppt/slideLayouts/slideLayout1.xml": f"<p:sldLayout {SPACES}/>",
    }
    for i, said in enumerate(slides, 1):
        parts[f"ppt/slides/slide{i}.xml"] = said
        parts[f"ppt/slides/_rels/slide{i}.xml.rels"] = rels(
            ("rl", "slideLayout", "../slideLayouts/slideLayout1.xml"), *links.get(i, [])
        )
    parts |= {n.replace("__", "/").replace("_dot_", "."): d for n, d in more.items()}
    out = io.BytesIO()
    with zipfile.ZipFile(out, "w") as z:
        z.writestr(
            "[Content_Types].xml",
            f'<Types xmlns="{TYPES}"><Default Extension="xml" ContentType="x"/></Types>',
        )
        for name, data in parts.items():
            z.writestr(name, data)
    return out


def merged(o: io.BytesIO, b: io.BytesIO, s: io.BytesIO) -> dict[str, str]:
    data = decks.merge(o, b, s)
    assert data is not None
    with zipfile.ZipFile(io.BytesIO(data)) as z:
        assert len(z.namelist()) == len(set(z.namelist()))
        return {n: z.read(n).decode() for n in z.namelist()}


def target(parts: dict[str, str], part: str, kind: str) -> str:
    """The part at the end of the one link of that kind."""
    folder, name = posixpath.split(part)
    found = re.findall(
        rf'Type="[^"]*/{kind}" Target="([^"]*)"', parts[f"{folder}/_rels/{name}.rels"]
    )
    assert len(found) == 1
    return posixpath.normpath(posixpath.join(folder, found[0]))


ONE, TWO = "ppt/slides/slide1.xml", "ppt/slides/slide2.xml"
INK = '<p:contentPart r:id="ink"/>'


def test_a_slide_nobody_edited_is_the_one_there_was():
    """With its ink, which the editor does not read; the one edited is the save's."""
    first = slide(shape(2, "A", "one"), INK)
    original = deck(
        first,
        slide(shape(2, "B", "two")),
        links={1: [("ink", "customXml", "../ink/ink1.xml")]},
        ppt__ink__ink1_dot_xml="<ink/>",
    )
    was = deck(slide(shape(7, "A", "one")), slide(shape(8, "B", "two")))
    now = deck(slide(shape(9, "A", "one")), slide(shape(3, "B", "tZwo")))
    parts = merged(original, was, now)
    assert parts[ONE] == first
    assert parts[target(parts, ONE, "customXml")] == "<ink/>"
    assert "tZwo" in parts[TWO]


def test_of_a_slide_that_was_edited_the_other_shapes_stay():
    kept = '<p:extLst><p:ext uri="{X}"/></p:extLst>'
    original = deck(slide(shape(5, "A", "one", kept), shape(6, "B", "two", kept)))
    was = deck(slide(shape(2, "A", "one"), shape(3, "B", "two")))
    now = deck(
        slide(shape(2, "A", "one"), shape(3, "B", "tZwo"), shape(4, "C", "three"))
    )
    said = merged(original, was, now)[ONE]
    assert re.findall(r'id="(\d+)" name="(\w)"', said) == [
        ("5", "A"),
        ("6", "B"),
        ("7", "C"),
    ]
    a, b, c = re.findall(r"<p:sp>.*?</p:sp>", said)
    assert "uri" in a
    assert "uri" not in b
    assert "tZwo" in b
    assert "three" in c


@pytest.mark.parametrize(
    "now",
    [
        slide(shape(3, "B", "two"), shape(2, "A", "one")),
        slide(shape(3, "B", "two")),
    ],
)
def test_shapes_that_are_moved_or_deleted(now):
    original = deck(slide(shape(5, "A", "one"), shape(6, "B", "two", "<p:kept/>")))
    was = deck(slide(shape(2, "A", "one"), shape(3, "B", "two")))
    said = merged(original, was, deck(now))[ONE]
    assert re.findall(r'name="(\w)"', said) == re.findall(r'name="(\w)"', now)
    assert "<p:kept/>" in said


def test_what_moves_on_a_slide_names_the_shapes_as_they_are_now():
    def timing(number: int) -> str:
        return f'<p:timing><p:spTgt spid="{number}"/></p:timing>'

    original = deck(slide(shape(5, "A", "one"), shape(6, "B", "two")))
    was = deck(slide(shape(2, "A", "one"), shape(3, "B", "two")))
    now = deck(slide(shape(2, "A", "one"), shape(3, "B", "tZwo"), after=timing(3)))
    assert 'spid="6"' in merged(original, was, now)[ONE]


NOTES = f"<p:notes {SPACES}><a:t>{{}}</a:t></p:notes>"
AT_NOTES = [("rn", "notesSlide", "../notesSlides/notesSlide1.xml")]


@pytest.mark.parametrize("written", ["", "new"])
def test_notes_written_on_a_slide_that_had_none(written):
    """And the empty page that each save gives it is not kept."""
    original = deck(slide(shape(2, "A", "one")))
    was, now = (
        deck(
            slide(shape(2, "A", "one")),
            links={1: AT_NOTES},
            ppt__notesSlides__notesSlide1_dot_xml=NOTES.format(text),
        )
        for text in ("", written)
    )
    parts = merged(original, was, now)
    if not written:
        assert not any("notesSlide" in n for n in parts)
        return
    assert written in parts[target(parts, ONE, "notesSlide")]


def test_a_comment_put_on_a_slide_that_was_not_edited():
    same = slide(shape(2, "A", "one"))
    now = deck(
        same,
        links={1: [("rc", "comments", "../comments/comment1.xml")]},
        ppt__comments__comment1_dot_xml="<new/>",
    )
    parts = merged(deck(same), deck(same), now)
    assert parts[target(parts, ONE, "comments")] == "<new/>"


JUMP = '<a:hlinkClick r:id="j"/>'


def test_a_jump_goes_to_the_slide_it_went_to():
    """The first slide is moved to the end."""

    def three(*order: int) -> io.BytesIO:
        said = {1: shape(2, "A", "one"), 2: shape(2, "B", "two", JUMP)}
        at = order.index(1) + 1
        return deck(
            *(slide(said[i]) for i in order),
            links={order.index(2) + 1: [("j", "slide", f"slide{at}.xml")]},
        )

    parts = merged(three(1, 2), three(1, 2), three(2, 1))
    assert target(parts, ONE, "slide") == TWO


def test_a_jump_that_was_changed_is_not_put_back():
    def jumps(to: int) -> io.BytesIO:
        return deck(
            slide(shape(2, "A", "one", JUMP)),
            slide(shape(2, "B", "two")),
            slide(shape(2, "C", "three")),
            links={1: [("j", "slide", f"slide{to}.xml")]},
        )

    parts = merged(jumps(2), jumps(2), jumps(3))
    assert target(parts, ONE, "slide").endswith("slide3.xml")


def test_a_prefix_of_two_namespaces_leaves_the_slide_to_the_save():
    """It may be named in an attribute, where nothing tells the one it is."""
    original = deck(slide(shape(5, "A", "one"), spaces=' xmlns:x="urn:a"'))
    now = slide(shape(2, "A", "oZne"), spaces=' xmlns:x="urn:b"')
    parts = merged(original, deck(slide(shape(2, "A", "one"))), deck(now))
    assert parts[ONE] == now


def test_a_picture_is_not_kept_twice():
    def one(name: str, text: str) -> io.BytesIO:
        return deck(
            slide(shape(2, "A", text), '<p:pic r:embed="i"/>'),
            links={1: [("i", "image", f"../media/{name}.png")]},
            **{f"ppt__media__{name}_dot_png": "picture"},
        )

    parts = merged(one("a", "one"), one("image1", "one"), one("image1", "one"))
    assert [n for n in parts if "/media/" in n] == ["ppt/media/image1.png"]


def test_two_masters_have_a_theme_each(tmp_path):
    """PowerPoint refuses a deck in which they share one."""
    path = tmp_path / "deck.pptx"
    theme = rels(("t", "theme", "../theme/theme1.xml"))
    path.write_bytes(
        deck(
            slide(shape(2, "A", "one")),
            **{
                "ppt/slideMasters/slideMaster1.xml": "<s/>",
                "ppt/slideMasters/_rels/slideMaster1.xml.rels": theme,
                "ppt/notesMasters/notesMaster1.xml": "<n/>",
                "ppt/notesMasters/_rels/notesMaster1.xml.rels": theme,
                "ppt/theme/theme1.xml": "<theme/>",
            },
        ).getvalue()
    )
    packages.own_themes(path)
    with zipfile.ZipFile(path) as z:
        parts = {n: z.read(n).decode() for n in z.namelist()}
    of_each = {
        target(parts, f"ppt/{master}", "theme")
        for master in ("slideMasters/slideMaster1.xml", "notesMasters/notesMaster1.xml")
    }
    assert len(of_each) == 2
    assert [parts[theme] for theme in of_each] == ["<theme/>"] * 2
    assert "/ppt/theme/theme1_2.xml" in parts["[Content_Types].xml"]

    written = path.read_bytes()
    packages.own_themes(path)
    assert path.read_bytes() == written


def test_what_is_not_a_deck_is_left():
    other = io.BytesIO()
    with zipfile.ZipFile(other, "w") as z:
        z.writestr("_rels/.rels", rels(("r", "officeDocument", "word/document.xml")))
    assert decks.merge(other, other, other) is None
