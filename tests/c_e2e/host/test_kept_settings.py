"""Settings a save kept nothing of: the editor does not read them, or read
them and did not write them (sdkjs 0051, core 0216)."""

from __future__ import annotations

import re
import time
import zipfile

import pytest
from support.blank import DOCUMENT, hyphenated, with_body
from support.documents import blank_of

from libera.host import apps
from libera.host.saving import SaveRequest, save_document
from libera.host.session import SESSIONS

PARAGRAPH = (
    "<w:suppressAutoHyphens/>",
    '<w:kinsoku w:val="0"/>',
    '<w:wordWrap w:val="0"/>',
    '<w:overflowPunct w:val="0"/>',
    '<w:topLinePunct w:val="1"/>',
    '<w:autoSpaceDE w:val="0"/>',
    '<w:autoSpaceDN w:val="0"/>',
    '<w:adjustRightInd w:val="0"/>',
    '<w:snapToGrid w:val="0"/>',
    '<w:mirrorIndents w:val="1"/>',
    '<w:textAlignment w:val="center"/>',
)
SECTION = (
    '<w:formProt w:val="0"/>',
    '<w:vAlign w:val="center"/>',
    '<w:docGrid w:type="lines" w:linePitch="360"/>',
)
A = "http://schemas.openxmlformats.org/drawingml/2006/main"
WP = "http://schemas.openxmlformats.org/drawingml/2006/wordprocessingDrawing"
WPS = "http://schemas.microsoft.com/office/word/2010/wordprocessingShape"


def shape(opening: str, position: str, wrap: str, closing: str) -> str:
    return (
        f'<w:r><w:drawing><wp:{opening} xmlns:wp="{WP}">{position}<wp:extent cx="914400"'
        f' cy="914400"/>{wrap}<wp:docPr id="7" name="s"/><wp:cNvGraphicFramePr/>'
        f'<a:graphic xmlns:a="{A}"><a:graphicData uri="{WPS}"><wps:wsp xmlns:wps="{WPS}">'
        '<wps:cNvSpPr/><wps:spPr><a:xfrm><a:off x="0" y="0"/><a:ext cx="914400"'
        ' cy="914400"/></a:xfrm><a:prstGeom prst="rect"><a:avLst/></a:prstGeom>'
        "</wps:spPr><wps:bodyPr/></wps:wsp></a:graphicData></a:graphic>"
        f"</wp:{closing}></w:drawing></w:r>"
    )


INLINE = shape(
    'inline distT="12700" distB="25400" distL="38100" distR="50800"', "", "", "inline"
)
BESIDE = shape(
    'anchor distT="0" distB="0" distL="0" distR="0" simplePos="0" relativeHeight="1"'
    ' behindDoc="0" locked="0" layoutInCell="1" allowOverlap="1"',
    '<wp:simplePos x="0" y="0"/><wp:positionH relativeFrom="column"><wp:posOffset>0'
    '</wp:posOffset></wp:positionH><wp:positionV relativeFrom="paragraph"><wp:posOffset>'
    "0</wp:posOffset></wp:positionV>",
    '<wp:wrapSquare wrapText="left"/>',
    "anchor",
)


def saved(part: str) -> str:
    session = SESSIONS["0"]
    log = session.change_log.path
    deadline = time.monotonic() + 30
    while not (log.exists() and log.stat().st_size) and time.monotonic() < deadline:
        time.sleep(0.5)
    time.sleep(1)  # for the last of the changes
    assert save_document(session, SaveRequest())["error"] == 0
    with zipfile.ZipFile(session.document) as z:
        return z.read(part).decode()


def held(text: str, element: str) -> int:
    """How often `element` is there, as written or with its default spelt out."""
    name, _, attributes = element.strip("</>").partition(" ")
    count = 0
    for found in re.findall(rf"<{name}\b([^>]*?)/>", text):
        wanted = dict(re.findall(r'w:(\w+)="([^"]*)"', attributes))
        has = dict(re.findall(r'w:(\w+)="([^"]*)"', found))
        same = {"0": "false", "1": "true"}
        count += all(
            has.get(k, "true") in {v, same.get(v, v)} for k, v in wanted.items()
        ) and (wanted != {} or has.get("val", "true") in {"1", "true", "on"})
    return count


def test_a_save_keeps_what_the_editor_does_not_read(editor_with, tmp_path):
    """Copied too, by a new paragraph and by a new section."""
    body = f"<w:p><w:pPr>{''.join(PARAGRAPH)}</w:pPr><w:r><w:t>one</w:t></w:r></w:p>"
    document = with_body(tmp_path, body)
    with zipfile.ZipFile(document) as z:
        parts = {n: z.read(n) for n in z.namelist()}
    text = re.sub(r"<w:docGrid[^>]*/>", "", parts[DOCUMENT].decode())
    assert text.count("</w:sectPr>") == 1
    text = text.replace("</w:sectPr>", "".join(SECTION) + "</w:sectPr>")
    parts[DOCUMENT] = text.encode()
    with zipfile.ZipFile(document, "w") as z:
        for name, data in parts.items():
            z.writestr(name, data)

    editor = editor_with([], document)
    # The click of `press` is below the text: the keys after it are the page's.
    editor.press("ControlOrMeta+Home")
    editor.page.keyboard.press("End")
    editor.page.keyboard.press("Enter")
    editor.frame.evaluate("() => Asc.editor.add_SectionBreak(0)")
    text = saved(DOCUMENT)

    paragraphs = {e: held(text, e) for e in PARAGRAPH}
    assert set(paragraphs.values()) == {3}, (paragraphs, text)
    assert {e: held(text, e) for e in SECTION} == dict.fromkeys(SECTION, 2), text


def test_a_save_keeps_a_pictures_margins_and_the_side_of_its_text(
    editor_with, tmp_path
):
    body = f"<w:p>{INLINE}</w:p><w:p>{BESIDE}<w:r><w:t>beside</w:t></w:r></w:p>"
    editor = editor_with([], with_body(tmp_path, body))
    editor.press("x")
    text = saved(DOCUMENT)

    [inline] = re.findall(r"<wp:inline ([^>]*)>", text)
    margins = dict(re.findall(r'dist(\w)="(\d+)"', inline))
    assert margins == {"T": "12700", "B": "25400", "L": "38100", "R": "50800"}
    assert re.findall(r'wrapText="(\w+)"', text) == ["left"]


def test_a_paragraph_that_bans_hyphens_has_none(editor_with, tmp_path):
    run = '<w:r><w:rPr><w:lang w:val="fr-FR"/></w:rPr><w:t>%s</w:t></w:r>'
    words = run % " ".join(["anticonstitutionnellement"] * 12)
    narrow = '<w:ind w:right="1200"/>'
    body = (
        f"<w:p><w:pPr>{narrow}</w:pPr>{words}</w:p>"
        f"<w:p><w:pPr><w:suppressAutoHyphens/>{narrow}</w:pPr>{words}</w:p>"
    )
    editor = editor_with([], document=hyphenated(tmp_path, body))
    may = """(n) => Asc.editor.WordControl.m_oLogicDocument.Content[n].Content
      .flatMap((run) => run.Content ?? []).some((i) => i.IsText?.() && i.isHyphenAfter())"""
    editor.frame.wait_for_function(f"() => ({may})(0)")
    assert not editor.frame.evaluate(may, 1)


SLIDE = "ppt/slides/slide1.xml"
SHAPE = (
    '<p:sp><p:nvSpPr><p:cNvPr id="77" name="Ours"/><p:cNvSpPr/><p:nvPr/></p:nvSpPr>'
    '<p:spPr><a:xfrm><a:off x="0" y="0"/><a:ext cx="3105337" cy="914400"/></a:xfrm>'
    '<a:prstGeom prst="rect"><a:avLst/></a:prstGeom></p:spPr><p:txBody><a:bodyPr/>'
    '<a:lstStyle/><a:p><a:pPr><a:spcBef><a:spcPct val="20000"/></a:spcBef><a:spcAft>'
    '<a:spcPct val="35000"/></a:spcAft></a:pPr><a:r><a:rPr lang="en-US" kern="1250"/>'
    '<a:t>one</a:t></a:r><a:endParaRPr lang="en-US" kern="0"/></a:p></p:txBody></p:sp>'
)
# The shape chosen as a click would.
SELECT = """() => {
  const graphics = Asc.editor.WordControl.m_oLogicDocument.Slides[0].graphicObjects;
  graphics.selectObject(graphics.getDrawingArray().find((s) => s.getObjectName() === "Ours"), 0);
}"""


@pytest.mark.parametrize("edited", [False, True])
def test_a_save_keeps_a_decks_percent_spacing_and_kerning(
    editor_with, tmp_path, edited
):
    """The spacing became none at all; points set in the editor replace it."""
    deck = tmp_path / "deck.pptx"
    blank_of(apps.SLIDES, deck)
    with zipfile.ZipFile(deck) as z:
        parts = {n: z.read(n) for n in z.namelist()}
    assert parts[SLIDE].count(b"</p:spTree>") == 1
    parts[SLIDE] = parts[SLIDE].replace(b"</p:spTree>", SHAPE.encode() + b"</p:spTree>")
    with zipfile.ZipFile(deck, "w") as z:
        for name, data in parts.items():
            z.writestr(name, data)

    editor = editor_with([], deck)
    editor.frame.evaluate(SELECT)
    editor.frame.evaluate(
        "() => Asc.editor.put_LineSpacingBeforeAfter(0, 25.4 / 12)"
        if edited
        else "() => Asc.editor.put_TextPrBold(true)"
    )
    text = saved(SLIDE)
    text = text[text.index('name="Ours"') :]

    spacing = re.findall(r'<a:(spc(?:Bef|Aft))><a:(spc\w+) val="(\d+)"', text)
    before = ("spcPts", "600") if edited else ("spcPct", "20000")
    assert spacing == [("spcBef", *before), ("spcAft", "spcPct", "35000")]
    assert re.findall(r'kern="(\d+)"', text) == ["1250", "0"]
