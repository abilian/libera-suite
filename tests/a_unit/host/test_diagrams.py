"""The diagrams that nobody changed are as they were."""

from __future__ import annotations

import io
import zipfile

import pytest

from libera.host import diagrams
from libera.host.packages import OFFICE, RELS, TYPES

KINDS = ("Data", "Layout", "QuickStyle", "Colors", "Drawing")
DIAGRAM = "http://schemas.openxmlformats.org/drawingml/2006/diagram"


def document(*some: tuple[str, str], first: int = 1) -> io.BytesIO:
    """Diagrams that each say something, and are drawn somehow."""
    body, links, parts = "", "", {}
    for i, (said, drawn) in enumerate(some, 1):
        ids = [f"rId{first + 10 * i + k}" for k in range(5)]
        body += (
            f'<dgm:relIds r:dm="{ids[0]}" r:lo="{ids[1]}" r:qs="{ids[2]}"'
            f' r:cs="{ids[3]}"/>'
        )
        data = f'<d><t>{said}</t><x:dataModelExt xmlns:x="x" relId="{ids[4]}"/></d>'
        for k, kind in enumerate(KINDS):
            name = f"word/diagrams/{kind.lower()}{i}.xml"
            links += (
                f'<Relationship Id="{ids[k]}" Type="{OFFICE}/diagram{kind}"'
                f' Target="/{name}"/>'
            )
            parts[name] = (data, "<l/>", "<q/>", "<c/>", f"<draw>{drawn}</draw>")[k]
    parts |= {
        "[Content_Types].xml": f'<Types xmlns="{TYPES}"/>',
        "_rels/.rels": f'<Relationships xmlns="{RELS}"><Relationship Id="r"'
        f' Type="{OFFICE}/officeDocument" Target="word/document.xml"/></Relationships>',
        "word/document.xml": f'<w xmlns:dgm="{DIAGRAM}" xmlns:r="{OFFICE}">{body}</w>',
        "word/_rels/document.xml.rels": f'<Relationships xmlns="{RELS}">{links}'
        "</Relationships>",
    }
    out = io.BytesIO()
    with zipfile.ZipFile(out, "w") as z:
        for name, data in parts.items():
            z.writestr(name, data)
    return out


def merged(*three: io.BytesIO) -> dict[str, str]:
    data = diagrams.merge(*three)
    assert data is not None
    with zipfile.ZipFile(io.BytesIO(data)) as z:
        return {n: z.read(n).decode() for n in z.namelist()}


def test_a_drawing_nobody_changed_is_the_one_there_was():
    """With the link to it by the id it has in the save."""
    parts = merged(
        document(("one", "as Word has it"), ("two", "as Word has it"), first=5),
        document(("one", "made again"), ("two", "made again")),
        document(("one", "made again"), ("tZwo", "made again")),
    )
    assert "as Word" in parts["word/diagrams/drawing1.xml"]
    assert 'relId="rId15"' in parts["word/diagrams/data1.xml"]
    assert "tZwo" in parts["word/diagrams/data2.xml"]
    assert "made again" in parts["word/diagrams/drawing2.xml"]


def test_one_that_was_deleted_leaves_the_others():
    parts = merged(
        document(("one", "1 as it was"), ("two", "2 as it was")),
        document(("one", "made again"), ("two", "made again")),
        document(("two", "made again")),
    )
    assert "2 as it was" in parts["word/diagrams/drawing1.xml"]


def test_one_that_is_drawn_otherwise_is_the_save_s():
    """Of another size, say, and saying the same."""
    parts = merged(
        document(("one", "as it was")),
        document(("one", "made again")),
        document(("one", "wider")),
    )
    assert "wider" in parts["word/diagrams/drawing1.xml"]


@pytest.mark.parametrize("some", [(), (("one", "x"),)])
def test_only_a_file_with_some_is_kept_to_be_merged(some):
    assert diagrams.has_some(document(*some)) is bool(some)
