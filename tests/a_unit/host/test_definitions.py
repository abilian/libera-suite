"""What the editor cannot change of a document is as it was after a save."""

from __future__ import annotations

from libera.host import definitions, packages
from libera.host.definitions import P14, W14, A, P, W, X


def parse(text: str):
    return packages.parse(text.encode())


def theme(name: str, latin: str, ea: str, scripts: str = "") -> str:
    font = f'<a:latin typeface="{latin}"/><a:ea typeface="{ea}"/><a:cs typeface=""/>'
    return (
        f'<a:theme xmlns:a="{A}" name="{name}"><a:fontScheme name="F"><a:majorFont>{font}'
        f"{scripts}</a:majorFont><a:minorFont>{font}</a:minorFont></a:fontScheme></a:theme>"
    )


JAPANESE = '<a:font script="Jpan" typeface="Gothic"/>'


def put_fonts_back(old: list[str], new: str) -> str:
    return definitions.theme_fonts([parse(t) for t in old], parse(new), new)


def test_a_theme_has_its_fonts_for_other_scripts():
    put = put_fonts_back(
        [theme("T", "Calibri", "", JAPANESE)], theme("T", "Calibri", "Arial")
    )
    assert "Gothic" in put
    assert "Arial" not in put


def test_a_theme_whose_fonts_are_others_has_none_of_them():
    new = theme("T", "Georgia", "Arial")
    assert put_fonts_back([theme("T", "Calibri", "", JAPANESE)], new) == new


def test_themes_of_one_name_have_each_its_own():
    old = [parse(theme("T", "Calibri", e)) for e in ("one", "two")]
    new = theme("T", "Calibri", "Arial")
    put = [definitions.theme_fonts(old, parse(new), new) for _ in range(2)]
    assert ["one" in put[0], "two" in put[1]] == [True, True]


def slide_styles(default: str, inside: str) -> str:
    return f'<a:tblStyleLst xmlns:a="{A}" def="{default}">{inside}</a:tblStyleLst>'


def test_the_table_styles_of_a_deck_are_those_it_had():
    old = slide_styles(
        "{1}",
        '<a:tblStyle styleId="{1}" styleName="one"><a:wholeTbl/></a:tblStyle>'
        '<a:tblStyle styleId="{2}" styleName="two"/>',
    )
    new = slide_styles(
        "{3}",
        '<a:tblStyle styleId="{2}" styleName="two"><a:band1H/></a:tblStyle>'
        '<a:tblStyle styleId="{3}" styleName="pasted"/>',
    )
    put = parse(definitions.slide_table_styles(parse(old), new))
    assert put.get("def") == "{1}"
    styles = {s.get("styleId"): [c.tag.split("}")[1] for c in s] for s in put}
    assert styles == {"{1}": ["wholeTbl"], "{2}": [], "{3}": []}


def styles(inside: str) -> str:
    return f'<w:styles xmlns:w="{W}" xmlns:w14="{W14}">{inside}</w:styles>'


def style(identity: str, name: str, inside: str, kind: str = "paragraph") -> str:
    return (
        f'<w:style w:type="{kind}" w:styleId="{identity}"><w:name w:val="{name}"/>'
        f"{inside}</w:style>"
    )


def test_a_word_style_keeps_its_aliases_in_their_place():
    old = styles(style("a", "A", '<w:aliases w:val="b"/><w:locked/>'))
    new = styles(style("a", "A", '<w:basedOn w:val="n"/><w:qFormat/><w:pPr/>'))
    put = parse(definitions.word_styles(parse(old), new))
    assert [c.tag.split("}")[1] for c in put[0]] == [
        "name",
        "aliases",
        "basedOn",
        "qFormat",
        "locked",
        "pPr",
    ]


def test_a_style_renamed_is_left_alone():
    old = styles(style("a", "A", '<w:aliases w:val="b"/>'))
    new = styles(style("a", "Other", ""))
    assert definitions.word_styles(parse(old), new) == new


def test_a_table_style_is_as_it_was_and_one_left_out_is_there():
    borders = '<w:tblPr><w:tblBorders><w:top w:color="auto"/></w:tblBorders></w:tblPr>'
    old = styles(
        style("t", "T", borders, "table")
        + style("u", "U", "<w:tblPr/>", "table")
        + style("v", "V", '<w:basedOn w:val="gone"/>', "table")
    )
    new = styles(
        style("t", "T", borders.replace("auto", "000000"), "table")
        + style("stgen1", "", "", "table")
    )
    put = definitions.word_styles(parse(old), new)
    assert 'w:color="auto"' in put
    assert "000000" not in put
    found = [s.get(f"{{{W}}}styleId") for s in parse(put)]
    assert found == ["t", "stgen1", "u"]


def settings(inside: str, ignorable: str = "w14") -> str:
    mc = "http://schemas.openxmlformats.org/markup-compatibility/2006"
    return (
        f'<w:settings xmlns:w="{W}" xmlns:w14="{W14}" xmlns:mc="{mc}"'
        f' mc:Ignorable="{ignorable}">{inside}</w:settings>'
    )


def children(text: str) -> list[str]:
    return [c.tag.split("}")[1] for c in parse(text)]


def test_settings_only_another_program_reads_are_there_in_order():
    old = settings(
        "<w:savePreviewPicture/><w:mirrorMargins/><w:docVars><w:docVar/></w:docVars>"
        '<w:compat><w:compatSetting w:name="a" w:val="1"/><w:compatSetting w:name="b"'
        ' w:val="0"/></w:compat><w:themeFontLang w:val="fr-FR"/>'
        '<w14:defaultImageDpi w14:val="300"/>'
    )
    new = settings(
        '<w:zoom/><w:defaultTabStop/><w:compat><w:compatSetting w:name="a" w:val="1"/>'
        '</w:compat><w:themeFontLang w:val="en-US"/><w:decimalSymbol/>'
    )
    put = definitions.settings(parse(old), new)
    # Not mirrorMargins, which the editor has a command for.
    assert children(put) == [
        "zoom",
        "defaultTabStop",
        "savePreviewPicture",
        "compat",
        "docVars",
        "themeFontLang",
        "decimalSymbol",
        "defaultImageDpi",
    ]
    assert 'w:val="fr-FR"' in put
    assert put.count('w:name="a"') == put.count('w:name="b"') == 1


def test_a_setting_of_a_namespace_that_cannot_be_ignored_is_not_added():
    old = settings('<w14:defaultImageDpi w14:val="300"/>')
    new = settings("<w:zoom/>", ignorable="")
    assert definitions.settings(parse(old), new) == new


def presentation(inside: str) -> str:
    return f'<p:presentation xmlns:p="{P}" xmlns:r="{definitions.OFFICE}">{inside}</p:presentation>'


def test_guides_are_there_beside_the_sections():
    guides, sections = min(definitions.GUIDES), "{521415D9}"
    old = presentation(
        f'<p:extLst><p:ext uri="{guides}"><g xmlns="{P14}"/></p:ext>'
        f'<p:ext uri="{sections}"><old xmlns="{P14}"/></p:ext></p:extLst>'
    )
    new = presentation(
        f'<p:extLst><p:ext uri="{sections}"><new xmlns="{P14}"/></p:ext></p:extLst>'
    )
    put = definitions.presentation_guides(parse(old), new)
    assert sorted(e.get("uri") for e in parse(put)[0]) == sorted([
        guides,
        sections,
    ])
    assert "old" not in put


def test_an_extension_that_refers_to_a_part_is_not_there():
    uri = min(definitions.GUIDES)
    old = presentation(
        f'<p:extLst><p:ext uri="{uri}"><g xmlns="{P14}" r:id="rId9"/></p:ext></p:extLst>'
    )
    new = presentation("")
    assert definitions.presentation_guides(parse(old), new) == new


def test_the_laser_keeps_its_colour():
    show = '<p:presentationPr xmlns:p="{}"><p:showPr><p:present/>{}</p:showPr></p:presentationPr>'
    colour = (
        f'<p:extLst><p:ext uri="u"><p14:laserClr xmlns:p14="{P14}"/></p:ext></p:extLst>'
    )
    old, new = show.format(P, colour), show.format(P, "")
    assert "laserClr" in definitions.slide_show(parse(old), new)


def test_a_new_table_of_a_workbook_has_the_style_it_had():
    old = (
        f'<styleSheet xmlns="{X}"><tableStyles defaultTableStyle="Ours"/></styleSheet>'
    )
    new = old.replace("Ours", "TableStyleMedium2")
    assert definitions.cell_table_styles(parse(old), new) == old


def fonts(*inside: str) -> str:
    each = "".join(f"<font>{i}</font>" for i in inside)
    return f'<styleSheet xmlns="{X}"><fonts count="{len(inside)}">{each}</fonts></styleSheet>'


def test_a_typeface_has_the_family_it_had_and_a_font_what_is_not_drawn():
    old = fonts(
        '<sz val="11"/><color indexed="8"/><name val="Calibri"/><family val="2"/>',
        '<shadow/><sz val="20"/><name val="Arial"/><family val="2"/><charset val="1"/>',
    )
    new = fonts(
        '<sz val="20"/><name val="Arial"/>',
        '<sz val="11"/><color rgb="FF000000"/><name val="Calibri"/><scheme val="minor"/>',
        '<sz val="11"/><name val="Arial"/>',
        '<sz val="11"/><name val="Other"/>',
    )
    assert definitions.cell_fonts(parse(old), new) == fonts(
        '<shadow/><sz val="20"/><name val="Arial"/><family val="2"/><charset val="1"/>',
        '<sz val="11"/><color rgb="FF000000"/><name val="Calibri"/><family val="2"/>'
        '<scheme val="minor"/>',
        '<sz val="11"/><name val="Arial"/><family val="2"/><charset val="1"/>',
        '<sz val="11"/><name val="Other"/>',
    )


def test_a_font_of_which_the_file_says_two_things_is_left_alone():
    old = fonts(
        '<name val="A"/><family val="2"/>', '<shadow/><name val="A"/><family val="3"/>'
    )
    new = fonts('<name val="A"/>')
    assert definitions.cell_fonts(parse(old), new) == new


def worksheet(view: str, after: str, errors: str = "") -> str:
    return (
        f'<worksheet xmlns="{X}"><sheetViews><sheetView {view}/></sheetViews><sheetData>'
        f"<row/></sheetData>{errors}{after}</worksheet>"
    )


def test_a_sheet_has_the_view_it_had_and_the_errors_to_ignore():
    errors = '<ignoredErrors><ignoredError sqref="A1" numberStoredAsText="1"/></ignoredErrors>'
    old = worksheet('showRuler="0" zoomScale="85" zoomScaleNormal="85"', "", errors)
    new = worksheet('zoomScale="100"', '<drawing id="1"/>')
    assert definitions.sheet(old, new) == worksheet(
        'zoomScale="100" showRuler="0"', '<drawing id="1"/>', errors
    )
    same = worksheet('zoomScale="85"', "")
    assert 'zoomScaleNormal="85"' in definitions.sheet(old, same)
    there = worksheet("", "", "<ignoredErrors/>")
    assert definitions.sheet(old, there).count("<ignoredErrors") == 1


def test_a_workbook_says_what_it_did_of_itself_and_of_its_names():
    old = (
        '<workbook><workbookPr filterPrivacy="1" date1904="1"/><definedNames>'
        '<definedName name="a" comment="why &amp; how">1</definedName>'
        '<definedName name="b" hidden="1">2</definedName></definedNames></workbook>'
    )
    new = (
        '<workbook><workbookPr/><definedNames><definedName name="a">3</definedName>'
        '<definedName name="c">4</definedName></definedNames></workbook>'
    )
    assert definitions.workbook(old, new, parse(old)) == (
        '<workbook><workbookPr filterPrivacy="1"/><definedNames><definedName name="a"'
        ' comment="why &amp; how">3</definedName><definedName name="c">4</definedName>'
        "</definedNames></workbook>"
    )


def test_a_table_says_what_it_did_of_itself_and_of_its_columns():
    column = '<tableColumn id="1" name="n"{}/>'
    old = (
        '<table id="1" comment="why">'
        + column.format(' dataCellStyle="s"')
        + "</table>"
    )
    new = (
        '<table id="9">' + column.format("") + '<tableColumn id="2" name="m"/></table>'
    )
    assert definitions.table(old, new) == (
        '<table id="9" comment="why">'
        + column.format(' dataCellStyle="s"')
        + '<tableColumn id="2" name="m"/></table>'
    )


def test_what_a_workbook_says_it_reckons_with():
    """Whose prefix may be declared at the top."""
    said = (
        '<ext uri="{B58B0392-4F1F-4190-BB64-5DF3571DCE5F}">'
        '<c:calcFeatures><c:feature name="LET"/></c:calcFeatures></ext>'
    )
    slicers = '<ext uri="{46BE6895-7355-4a93-B00E-2C351335B9C9}"/>'
    space = f'xmlns="{X}"'
    old = (
        f'<workbook {space} xmlns:c="urn:c"><extLst>{slicers}{said}</extLst></workbook>'
    )
    for new in (
        f"<workbook {space}></workbook>",
        f"<workbook {space}><extLst>{slicers}</extLst></workbook>",
    ):
        for text in (new, definitions.workbook(old, new, parse(old))):
            made = definitions.workbook(old, text, parse(old))
            root = parse(made)
            assert len(root.findall(f"{{{X}}}extLst")) == 1
            assert len(list(root.iter("{urn:c}feature"))) == 1
            assert made.count("46BE6895") == new.count("46BE6895")
