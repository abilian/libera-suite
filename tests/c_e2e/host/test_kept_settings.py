"""Settings a save kept nothing of: the editor does not read them, or read
them and did not write them (sdkjs 0051, core 0216)."""

from __future__ import annotations

import re
import time
import zipfile

import pytest
from support import probes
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
    """The one part whose name this is, as a pattern."""
    session = SESSIONS["0"]
    log = session.change_log.path
    deadline = time.monotonic() + 30
    while not (log.exists() and log.stat().st_size) and time.monotonic() < deadline:
        time.sleep(0.5)
    time.sleep(1)  # for the last of the changes
    assert save_document(session, SaveRequest())["error"] == 0
    with zipfile.ZipFile(session.document) as z:
        (name,) = [n for n in z.namelist() if re.fullmatch(part, n)]
        return z.read(name).decode()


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


W14 = "http://schemas.microsoft.com/office/word/2010/wordml"
RUN = (
    '<w:noProof/><w:w w:val="90"/><w:em w:val="dot"/>'
    f'<w14:glow xmlns:w14="{W14}" w14:rad="63500"><w14:srgbClr w14:val="FF0000"/></w14:glow>'
    f'<w14:shadow xmlns:w14="{W14}" w14:blurRad="38100" w14:dist="25400" w14:dir="2700000"'
    ' w14:sx="100000" w14:sy="100000" w14:kx="0" w14:ky="0" w14:algn="tl"><w14:srgbClr'
    ' w14:val="123456"/></w14:shadow>'
    f'<w14:numForm xmlns:w14="{W14}" w14:val="oldStyle"/>'
    f'<w14:stylisticSets xmlns:w14="{W14}"><w14:styleSet w14:id="1"/></w14:stylisticSets>'
)
KEPT_OF_RUN = ("w:noProof", "w:w", "w:em", "w14:glow", "w14:shadow", "w14:numForm")


@pytest.mark.parametrize("cleared", [False, True])
def test_a_save_keeps_the_effects_of_a_run_until_its_format_is_cleared(
    editor_with, tmp_path, cleared
):
    body = f"<w:p><w:r><w:rPr>{RUN}</w:rPr><w:t>effects</w:t></w:r></w:p>"
    editor = editor_with([], with_body(tmp_path, body))
    editor.press("ControlOrMeta+Home")
    editor.page.keyboard.press("ArrowRight")
    if cleared:
        editor.frame.evaluate(
            "() => { const d = Asc.editor.WordControl.m_oLogicDocument;"
            " d.SelectAll(); Asc.editor.ClearFormating(); }"
        )
    else:
        editor.page.keyboard.type("y")  # in the run, which is cut in two nowhere
    text = saved(DOCUMENT)

    names = (*KEPT_OF_RUN, "w14:styleSet")
    found = [name for name in names if re.search(rf"<{name}[ />]", text)]
    assert found == ([] if cleared else list(names)), text


RUBY = (
    '<w:ruby><w:rubyPr><w:rubyAlign w:val="center"/><w:hps w:val="10"/>'
    '<w:hpsRaise w:val="18"/><w:hpsBaseText w:val="21"/><w:lid w:val="ja-JP"/>'
    "</w:rubyPr><w:rt><w:r><w:t>kan</w:t></w:r></w:rt><w:rubyBase><w:r><w:t>BASE</w:t>"
    "</w:r></w:rubyBase></w:ruby>"
)
PIECES = (
    "<w:rt><w:r><w:t>kan</w:t></w:r></w:rt>",
    "<w:softHyphen/>",
    '<w:sym w:char="F0FC" w:font="Wingdings" />',
)
EDIT_PIECES = {
    "typed beside": None,
    "bold": "put_TextPrBold(true)",
    "cleared": "ClearFormating()",
}


@pytest.mark.parametrize("edit", EDIT_PIECES)
def test_a_save_keeps_what_stands_over_text_and_between_letters(
    editor_with, tmp_path, edit
):
    """Ruby, a soft hyphen and a symbol: the editor has the text they stand
    for, and what it does to that text leaves them."""
    body = (
        f"<w:p><w:r>{RUBY}<w:t>co</w:t><w:softHyphen/><w:t>op</w:t>"
        '<w:sym w:font="Wingdings" w:char="F0FC"/></w:r></w:p>'
    )
    editor = editor_with([], with_body(tmp_path, body))
    editor.press("ControlOrMeta+Home")
    if EDIT_PIECES[edit]:
        editor.frame.evaluate(
            "() => { const d = Asc.editor.WordControl.m_oLogicDocument;"
            f" d.SelectAll(); Asc.editor.{EDIT_PIECES[edit]}; }}"
        )
    else:
        editor.page.keyboard.press("End")
        editor.page.keyboard.type("y")
    text = saved(DOCUMENT)

    assert [piece for piece in PIECES if text.count(piece) != 1] == [], text
    plain = "".join(re.findall(r"<w:t[ >][^<]*", text))
    assert "BASE" in plain, text
    if edit == "bold":
        base = text[text.index("<w:rubyBase>") : text.index("</w:rubyBase>")]
        assert re.search(r"<w:b[ /]", base), text


def test_an_underline_is_of_its_kind_while_there_is_one(editor_with, tmp_path):
    def run(text: str, kind: str) -> str:
        properties = f'<w:rPr><w:u w:val="{kind}" w:color="FF0000"/></w:rPr>'
        return f"<w:p><w:r>{properties}<w:t>{text}</w:t></w:r></w:p>"

    body = run("one", "double") + run("two", "wave")
    editor = editor_with([], with_body(tmp_path, body))
    editor.press("ControlOrMeta+Home")
    editor.page.keyboard.press("Shift+End")
    editor.frame.evaluate("() => Asc.editor.put_TextPrUnderline(false)")
    text = saved(DOCUMENT)

    kinds = re.findall(r'<w:u [^>]*w:val="(\w+)"', text)
    assert "double" not in kinds, text
    assert kinds.count("wave") == 1, text
    assert re.search(r'<w:u w:color="FF0000" w:val="wave"', text, re.IGNORECASE), text


DETAILS = 'panose="020F0302020204030204" pitchFamily="34" charset="0"'
DRAWN = (
    '<p:sp><p:nvSpPr><p:cNvPr id="77" name="Ours"/><p:cNvSpPr/><p:nvPr/></p:nvSpPr>'
    '<p:spPr><a:xfrm><a:off x="0" y="0"/><a:ext cx="3105337" cy="914400"/></a:xfrm>'
    '<a:prstGeom prst="rect"><a:avLst/></a:prstGeom><a:gradFill><a:gsLst><a:gs pos="0">'
    '<a:srgbClr val="FF0000"/></a:gs><a:gs pos="100000"><a:srgbClr val="00FF00"/></a:gs>'
    '</a:gsLst><a:path path="circle"><a:fillToRect l="50000" t="-80000" r="50000"'
    ' b="180000"/></a:path></a:gradFill><a:scene3d><a:camera prst="orthographicFront"/>'
    '<a:lightRig rig="threePt" dir="t"/></a:scene3d><a:sp3d prstMaterial="metal">'
    '<a:bevelT w="63500" h="25400"/></a:sp3d></p:spPr><p:txBody><a:bodyPr><a:scene3d>'
    '<a:camera prst="orthographicFront"/><a:lightRig rig="flat" dir="t"/></a:scene3d>'
    "</a:bodyPr><a:lstStyle/><a:p>"
    '<a:pPr algn="dist" fontAlgn="base" eaLnBrk="0" hangingPunct="0"/>'
    '<a:r><a:rPr lang="en-SI" altLang="fr-FR" u="dbl" baseline="12000" noProof="1">'
    '<a:effectLst><a:glow rad="63500"><a:srgbClr val="FF0000"/></a:glow></a:effectLst>'
    f'<a:latin typeface="Calibri" {DETAILS}/><a:sym typeface="Wingdings"/></a:rPr>'
    "<a:t>one</a:t></a:r></a:p></p:txBody></p:sp>"
)
SAID = {
    "fillToRect": ("l", "t", "r", "b"),
    "bevelT": ("w", "h"),
    "pPr": ("algn", "fontAlgn", "eaLnBrk", "hangingPunct"),
    "rPr": ("lang", "altLang", "u", "baseline", "noProof"),
    "glow": ("rad",),
    "latin": ("typeface", "panose", "pitchFamily", "charset"),
    "sym": ("typeface",),
}


def said(text: str) -> dict[str, dict[str, str | None]]:
    text = text[text.index('name="Ours"') :]
    found = {}
    for element, names in SAID.items():
        match = re.search(rf"<a:{element}\b([^>]*)>", text)
        has = dict(re.findall(r'(\w+)="([^"]*)"', match[1])) if match else {}
        found[element] = {n: has.get(n) for n in names}
    found["rigs"] = dict(enumerate(re.findall(r'<a:lightRig rig="(\w+)"', text)))
    return found


EDITS = {
    "bold": ("put_TextPrBold(true)", {}),
    "another font": (
        'put_TextPrFontName("Arial")',
        {"latin": dict.fromkeys(SAID["latin"]) | {"typeface": "Arial"}},
    ),
    "underlined no more": ("put_TextPrUnderline(false)", {"u": "none"}),
}


@pytest.mark.parametrize("edit", EDITS)
def test_a_save_keeps_the_effects_and_the_details_of_a_shape(
    editor_with, tmp_path, edit
):
    """Until what they are about is changed."""
    deck = tmp_path / "deck.pptx"
    blank_of(apps.SLIDES, deck)
    with zipfile.ZipFile(deck) as z:
        parts = {n: z.read(n) for n in z.namelist()}
    parts[SLIDE] = parts[SLIDE].replace(b"</p:spTree>", DRAWN.encode() + b"</p:spTree>")
    with zipfile.ZipFile(deck, "w") as z:
        for name, data in parts.items():
            z.writestr(name, data)
    expected = said(DRAWN)
    command, changes = EDITS[edit]
    for name, change in changes.items():
        if name == "u":
            expected["rPr"]["u"] = change
        else:
            expected[name] = change

    editor = editor_with([], deck)
    editor.frame.evaluate(SELECT)
    editor.frame.evaluate(f"() => Asc.editor.{command}")

    assert said(saved(SLIDE)) == expected


SECTIONS = "http://schemas.microsoft.com/office/powerpoint/2010/main"


def test_a_save_keeps_the_sections_of_a_deck(editor_with, tmp_path):
    """Gone, every one of them. A new slide is in that of the one before it."""
    deck = tmp_path / "deck.pptx"
    blank_of(apps.SLIDES, deck)
    with zipfile.ZipFile(deck) as z:
        parts = {n: z.read(n) for n in z.namelist()}
    part = "ppt/presentation.xml"
    text = parts[part].decode()
    text = re.sub(r"<p:extLst>.*?</p:extLst>", "", text, flags=re.DOTALL)
    text = re.sub(r'(<p:sldId [^>]*\bid=)"\d+"', r'\1"913"', text)
    assert text.count('"913"') == 1
    section = (
        '<p14:section name="{}" id="{{6F2F2A3C-0F6E-4B0E-8B1C-01234567890{}}}">'
        "<p14:sldIdLst>{}</p14:sldIdLst></p14:section>"
    )
    sections = section.format("First", 1, '<p14:sldId id="913"/>') + section.format(
        "Empty", 2, ""
    )
    text = text.replace(
        "</p:presentation>",
        '<p:extLst><p:ext uri="{521415D9-36F7-43E2-AB2F-B90AF26B5E84}"><p14:sectionLst'
        f' xmlns:p14="{SECTIONS}">{sections}</p14:sectionLst></p:ext></p:extLst>'
        "</p:presentation>",
    )
    parts[part] = text.encode()
    with zipfile.ZipFile(deck, "w") as z:
        for name, data in parts.items():
            z.writestr(name, data)

    editor = editor_with([], deck)
    editor.frame.evaluate("() => Asc.editor.AddSlide(0)")
    text = saved(part)

    slides = re.findall(r'<p:sldId [^>]*\bid="(\d+)"', text)
    assert len(slides) == 2
    found = re.findall(
        r'<p14:section name="(\w+)" id="[^"]*">(.*?)</p14:section>', text, re.DOTALL
    )
    assert [(n, re.findall(r'id="(\d+)"', s)) for n, s in found] == [
        ("First", slides),
        ("Empty", []),
    ]


NUMBERS = (
    '<c:numLit><c:formatCode>General</c:formatCode><c:ptCount val="2"/><c:pt idx="0">'
    '<c:v>1</c:v></c:pt><c:pt idx="1"><c:v>3</c:v></c:pt></c:numLit>'
)
AXIS = (
    '<c:valAx><c:axId val="{}"/><c:scaling><c:orientation val="minMax"/></c:scaling>'
    '<c:delete val="0"/><c:axPos val="{}"/><c:crossAx val="{}"/></c:valAx>'
)
BUBBLES = (
    '<c:chartSpace><c:roundedCorners val="0"/><c:chart><c:autoTitleDeleted val="1"/>'
    '<c:plotArea><c:bubbleChart><c:varyColors val="0"/><c:ser><c:idx val="0"/>'
    f'<c:order val="0"/><c:xVal>{NUMBERS}</c:xVal><c:yVal>{NUMBERS}</c:yVal><c:bubbleSize>'
    f'{NUMBERS}</c:bubbleSize></c:ser><c:axId val="1"/><c:axId val="2"/></c:bubbleChart>'
    f"{AXIS.format(1, 'b', 2)}{AXIS.format(2, 'l', 1)}</c:plotArea></c:chart></c:chartSpace>"
)
OF_THE_FIRST = (
    "Asc.editor.WordControl.m_oLogicDocument.Slides[0].cSld.spTree"
    ".find(s => s.getObjectType() === AscDFH.historyitem_type_ChartSpace)"
)
CHANGES = {
    "nothing": "",
    "its place": f"{OF_THE_FIRST}.spPr.xfrm.setOffX(40);",
    "its corners": f"{OF_THE_FIRST}.setRoundedCorners(true);",
}


@pytest.mark.parametrize("change", CHANGES)
def test_a_chart_is_written_again_only_if_it_was_changed(editor_with, tmp_path, change):
    """The editor draws a bubble chart as points, and would write points."""
    deck = probes.slides(tmp_path / "deck.pptx", [(0, probes.Probe("chart", BUBBLES))])
    editor = editor_with([], deck)
    editor.frame.evaluate(
        "() => { const d = Asc.editor.WordControl.m_oLogicDocument;"
        " AscCommon.History.Create_NewPoint(0);"
        f" {CHANGES[change]} d.Recalculate(); Asc.editor.AddSlide(0); }}"
    )
    text = saved(r"ppt/charts/\w+\.xml")
    changed = change == "its corners"
    assert ("bubbleChart" in text) != changed, text
    assert ('roundedCorners val="1"' in text) == changed, text


def test_a_hidden_shape_is_kept_and_is_not_selected(editor_with, tmp_path):
    shapes = [
        (0, probes.Probe("named", '<p:cNvPr id="7" name="text" hidden="1"/>')),
        (1, probes.Probe("named", '<p:cNvPr id="7" name="text"/>')),
    ]
    editor = editor_with([], probes.slides(tmp_path / "deck.pptx", shapes))
    names = editor.frame.evaluate(
        "() => { const d = Asc.editor.WordControl.m_oLogicDocument;"
        " d.Slides[0].graphicObjects.selectAll();"
        " return d.Slides[0].graphicObjects.selectedObjects"
        ".map(s => s.getUniNvProps().cNvPr.name); }"
    )
    editor.frame.evaluate("() => Asc.editor.AddSlide(0)")
    assert names == [probes.mark(1)]
    text = saved("ppt/slides/slide1.xml")
    assert re.search(rf'name="{probes.mark(0)}"[^>]* hidden="1"', text), text
