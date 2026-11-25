"""What x2t does not read is carried from the file that was open."""

from __future__ import annotations

import re
import zipfile
from typing import TYPE_CHECKING

import pytest

from libera.host.carrying import OFFICE, RELS, TYPES, P, W, carry_over, identity_of

if TYPE_CHECKING:
    from pathlib import Path

HEAD = '<?xml version="1.0" encoding="UTF-8"?>'
LABEL = "http://schemas.microsoft.com/office/2020/02/relationships/classificationlabels"


def rels(*links: tuple[str, str, str]) -> str:
    inside = "".join(
        f'<Relationship Id="{i}" Type="{t}" Target="{target}"/>'
        for i, t, target in links
    )
    return f'{HEAD}<Relationships xmlns="{RELS}">{inside}</Relationships>'


def types(**overrides: str) -> str:
    inside = "".join(
        f'<Override PartName="{part}" ContentType="{kind}"/>'
        for part, kind in overrides.items()
    )
    return (
        f'{HEAD}<Types xmlns="{TYPES}"><Default Extension="xml" ContentType="text/xml"/>'
        f'<Default Extension="fntdata" ContentType="font"/>{inside}</Types>'
    )


def package(path: Path, parts: dict[str, str]) -> Path:
    with zipfile.ZipFile(path, "w") as z:
        for name, data in parts.items():
            z.writestr(name, data)
    return path


def read(path: Path) -> dict[str, str]:
    with zipfile.ZipFile(path) as z:
        assert len(z.namelist()) == len(set(z.namelist()))
        return {n: z.read(n).decode() for n in z.namelist()}


DECK = ("rId1", f"{OFFICE}/officeDocument", "ppt/presentation.xml")


def presentation(inside: str) -> str:
    return f'{HEAD}<p:presentation xmlns:p="{P}" xmlns:r="{OFFICE}">{inside}</p:presentation>'


ORIGINAL = {
    "[Content_Types].xml": types(**{
        "/ppt/handoutMasters/handoutMaster1.xml": "handout",
        "/ppt/theme/theme1.xml": "theme",
        "/docMetadata/LabelInfo.xml": "label",
    }),
    "_rels/.rels": rels(DECK, ("rId2", LABEL, "docMetadata/LabelInfo.xml")),
    "docMetadata/LabelInfo.xml": "<label/>",
    "ppt/presentation.xml": presentation(
        "<p:sldMasterIdLst/>"
        '<p:handoutMasterIdLst><p:handoutMasterId r:id="rId7"/></p:handoutMasterIdLst>'
        '<p:sldSz/><p:notesSz cx="1" cy="1"/><p:embeddedFontLst><p:embeddedFont>'
        '<p:font typeface="Hind"/><p:regular r:id="rId8"/></p:embeddedFont>'
        "</p:embeddedFontLst>"
    ),
    "ppt/_rels/presentation.xml.rels": rels(
        ("rId7", f"{OFFICE}/handoutMaster", "handoutMasters/handoutMaster1.xml"),
        ("rId8", f"{OFFICE}/font", "fonts/font1.fntdata"),
    ),
    "ppt/handoutMasters/handoutMaster1.xml": "<handout/>",
    "ppt/handoutMasters/_rels/handoutMaster1.xml.rels": rels((
        "rId1",
        f"{OFFICE}/theme",
        "../theme/theme1.xml",
    )),
    "ppt/theme/theme1.xml": "<the-handouts/>",
    "ppt/fonts/font1.fntdata": "font",
}
WRITTEN = {
    "[Content_Types].xml": types(**{"/ppt/theme/theme1.xml": "theme"}),
    "_rels/.rels": rels(DECK),
    "ppt/presentation.xml": presentation(
        '<p:sldMasterIdLst></p:sldMasterIdLst><p:sldSz/><p:notesSz cx="1" cy="1"></p:notesSz>'
        "<p:defaultTextStyle/>"
    ),
    "ppt/_rels/presentation.xml.rels": rels((
        "rId7",
        f"{OFFICE}/theme",
        "theme/theme1.xml",
    )),
    "ppt/theme/theme1.xml": "<the-slides/>",
}


@pytest.fixture
def carried(tmp_path) -> dict[str, str]:
    written = package(tmp_path / "written.pptx", WRITTEN)
    carry_over(package(tmp_path / "original.pptx", ORIGINAL), written)
    return read(written)


def target_of(parts: dict[str, str], part: str, kind: str) -> tuple[str, str]:
    [found] = [
        r for r in re.findall(r"<Relationship [^>]*>", parts[part]) if f"/{kind}" in r
    ]
    return (
        re.findall(r'Id="([^"]+)"', found)[0],
        re.findall(r'Target="([^"]+)"', found)[0],
    )


def test_a_part_comes_with_its_content_type_and_its_link(carried):
    assert carried["docMetadata/LabelInfo.xml"] == "<label/>"
    assert target_of(carried, "_rels/.rels", "classificationlabels")[1] == (
        "docMetadata/LabelInfo.xml"
    )
    assert (
        '<Override PartName="/docMetadata/LabelInfo.xml" ContentType="label"/>'
        in carried["[Content_Types].xml"]
    )


def test_a_name_that_is_taken_is_not_written_over(carried):
    assert carried["ppt/theme/theme1.xml"] == "<the-slides/>"
    _, theme = target_of(
        carried, "ppt/handoutMasters/_rels/handoutMaster1.xml.rels", "theme"
    )
    assert carried[f"ppt/{theme.removeprefix('../')}"] == "<the-handouts/>"


def test_what_names_a_part_says_its_new_id_in_its_place(carried):
    text = carried["ppt/presentation.xml"]
    handout, _ = target_of(carried, "ppt/_rels/presentation.xml.rels", "handoutMaster")
    font, _ = target_of(carried, "ppt/_rels/presentation.xml.rels", "font")
    assert len({handout, font, "rId7"}) == 3
    assert re.search(rf'handoutMasterId [^>]*id="{handout}"', text)
    assert re.search(rf'regular [^>]*id="{font}"', text)
    order = ["sldMasterIdLst", "handoutMasterIdLst", "sldSz", "notesSz"]
    order += ["embeddedFontLst", "defaultTextStyle"]
    places = [text.index(f":{name}") for name in order]
    assert places == sorted(places)


def test_a_second_save_carries_nothing_twice(tmp_path, carried):
    again = package(tmp_path / "again.pptx", WRITTEN)
    carry_over(tmp_path / "written.pptx", again)
    assert read(again).keys() == carried.keys()


def test_x2ts_own_is_kept_where_it_wrote_one(tmp_path):
    mine = {
        **WRITTEN,
        "ppt/presentation.xml": presentation(
            '<p:handoutMasterIdLst><p:handoutMasterId r:id="rId9"/>'
            "</p:handoutMasterIdLst>"
        ),
        "ppt/_rels/presentation.xml.rels": rels((
            "rId9",
            f"{OFFICE}/handoutMaster",
            "handoutMasters/handoutMaster1.xml",
        )),
        "ppt/handoutMasters/handoutMaster1.xml": "<mine/>",
    }
    written = package(tmp_path / "written.pptx", mine)
    carry_over(package(tmp_path / "original.pptx", ORIGINAL), written)
    assert read(written)["ppt/handoutMasters/handoutMaster1.xml"] == "<mine/>"
    assert read(written)["ppt/presentation.xml"].count("<p:handoutMasterIdLst") == 1


def fonts(inside: str) -> dict[str, str]:
    return {
        "[Content_Types].xml": types(),
        "_rels/.rels": rels(("rId1", f"{OFFICE}/officeDocument", "word/document.xml")),
        "word/document.xml": "<document/>",
        "word/fontTable.xml": f'{HEAD}<w:fonts xmlns:w="{W}" xmlns:r="{OFFICE}">{inside}</w:fonts>',
    }


def test_a_font_says_what_it_did_and_a_new_one_stays(tmp_path):
    original = package(
        tmp_path / "original.docx",
        fonts(
            '<w:font w:name="Inter"><w:altName w:val="Calibri"/></w:font>'
            '<w:font w:name="Old"><w:charset w:val="02"/></w:font>'
        ),
    )
    written = package(
        tmp_path / "written.docx",
        fonts('<w:font w:name="Inter"></w:font><w:font w:name="New"/>'),
    )
    carry_over(original, written)
    table = read(written)["word/fontTable.xml"]
    assert sorted(re.findall(r'w:font [^>]*w:name="(\w+)"', table)) == [
        "Inter",
        "New",
        "Old",
    ]
    assert 'altName w:val="Calibri"' in table
    assert 'charset w:val="02"' in table


@pytest.mark.parametrize(
    "change",
    [
        {"docMetadata/LabelInfo.xml": None},  # a link to nothing
        {
            "_rels/.rels": rels((
                "rId1",
                f"{OFFICE}/officeDocument",
                "word/document.xml",
            ))
        },
        {"_rels/.rels": '<!DOCTYPE a [<!ENTITY b "c">]>' + rels(DECK)},
        {"_rels/.rels": "<Relationships"},
        {"[Content_Types].xml": None},
    ],
)
def test_an_original_that_cannot_be_read_leaves_the_document_whole(tmp_path, change):
    parts = {k: v for k, v in {**ORIGINAL, **change}.items() if v is not None}
    if change == {"docMetadata/LabelInfo.xml": None}:
        parts = {k: parts[k] for k in ("[Content_Types].xml", "_rels/.rels")}
    written = package(tmp_path / "written.pptx", WRITTEN)
    before = read(written)
    carry_over(package(tmp_path / "original.pptx", parts), written)
    assert read(written) == before
    assert sorted(p.name for p in tmp_path.iterdir()) == [
        "original.pptx",
        "written.pptx",
    ]


def test_what_is_not_a_package_is_left_alone(tmp_path):
    original = tmp_path / "original.csv"
    original.write_text("a,b")
    written = package(tmp_path / "written.xlsx", WRITTEN)
    before = written.read_bytes()
    carry_over(original, written)
    assert written.read_bytes() == before


CHART = f"{OFFICE}/chart"
BUBBLES = '<c:chartSpace xmlns:c="c"><c:bubbleChart/></c:chartSpace>'
POINTS = '<c:chartSpace xmlns:c="c"><c:scatterChart/></c:chartSpace>'


def deck(chart: str, **others: str) -> dict[str, str]:
    """A slide and its chart, with its workbook and its colours."""
    return {
        "[Content_Types].xml": types(**{f"/{n}": "kind" for n in others}),
        "_rels/.rels": rels(DECK),
        "ppt/presentation.xml": presentation("<p:sldSz/>"),
        "ppt/slides/slide1.xml": "<slide/>",
        "ppt/slides/_rels/slide1.xml.rels": rels((
            "rId1",
            CHART,
            "../charts/chart1.xml",
        )),
        "ppt/charts/chart1.xml": chart,
        "ppt/charts/_rels/chart1.xml.rels": rels(
            *(
                (f"rId{n}", f"{OFFICE}/kind{n}", f"../../{name}")
                for n, name in enumerate(others)
            )
        ),
        **others,
    }


def marked(chart: str, kept: str) -> str:
    size, number = identity_of(kept.encode())
    return chart.replace(
        "<c:chartSpace", f"<!--libera:kept:{size}-{number}:--><c:chartSpace", 1
    )


@pytest.mark.parametrize("of", [BUBBLES, POINTS.replace("scatter", "radar")])
def test_a_chart_nobody_changed_is_the_one_there_was(tmp_path, of):
    """Found by its bytes, whatever its name: another's is not taken."""
    old = deck(
        BUBBLES, **{"ppt/embeddings/a.xlsx": "book", "ppt/charts/colors1.xml": "<c/>"}
    )
    new = deck(
        marked(POINTS, of),
        **{"ppt/embeddings/b.xlsx": "another", "ppt/charts/colors1.xml": "<d/>"},
    )
    written = package(tmp_path / "new.pptx", new)
    carry_over(package(tmp_path / "old.pptx", old), written)

    parts = read(written)
    if of != BUBBLES:
        assert parts == new
        return
    assert parts["ppt/charts/chart1.xml"] == BUBBLES
    assert parts["ppt/embeddings/a.xlsx"] == "book"
    assert parts["ppt/charts/colors1.xml"] == "<c/>"
    assert "ppt/embeddings/b.xlsx" not in parts
    assert "b.xlsx" not in parts["[Content_Types].xml"]
    assert "ppt/charts/colors1.xml" in parts["[Content_Types].xml"]
    targets = re.findall(r'Target="([^"]*)"', parts["ppt/charts/_rels/chart1.xml.rels"])
    assert sorted(targets) == ["../embeddings/a.xlsx", "colors1.xml"]


def test_a_chart_that_was_changed_stays_as_it_was_written(tmp_path):
    old = deck(BUBBLES, **{"ppt/embeddings/a.xlsx": "book"})
    new = deck(POINTS, **{"ppt/embeddings/b.xlsx": "another"})
    written = package(tmp_path / "new.pptx", new)
    carry_over(package(tmp_path / "old.pptx", old), written)
    assert read(written)["ppt/charts/chart1.xml"] == POINTS
