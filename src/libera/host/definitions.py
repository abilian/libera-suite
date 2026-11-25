"""A document's definitions that the editor uses and cannot change, as they were.

A theme's fonts for other scripts, the styles of tables, a setting only another
program reads: the engine keeps of each what it draws with, and a save wrote
that. Nothing in the editor changes them, so they are taken back from the file
that is open, into the part x2t has written. Each function takes the two parts,
the old as XML and the new as text, and gives the new one.
"""

from __future__ import annotations

import re
from typing import TYPE_CHECKING
from xml.etree import ElementTree as ET
from xml.sax.saxutils import quoteattr, unescape

if TYPE_CHECKING:
    from collections.abc import Iterable

OFFICE = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"
P = "http://schemas.openxmlformats.org/presentationml/2006/main"
W = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"
A = "http://schemas.openxmlformats.org/drawingml/2006/main"
X = "http://schemas.openxmlformats.org/spreadsheetml/2006/main"
W14 = "http://schemas.microsoft.com/office/word/2010/wordml"
P14 = "http://schemas.microsoft.com/office/powerpoint/2010/main"
P15 = "http://schemas.microsoft.com/office/powerpoint/2012/main"
for _prefix, _uri in (
    ("p", P), ("w", W), ("a", A), ("r", OFFICE),
    ("w14", W14), ("p14", P14), ("p15", P15),
):  # fmt: skip
    ET.register_namespace(_prefix, _uri)


def _space(name: str) -> str:
    return name[1:].split("}", maxsplit=1)[0] if name.startswith("{") else ""


def _text(element: ET.Element, *allowed: str) -> str:
    """The element as text, and of it only the namespaces allowed, its own
    first: another must be declared ignorable, and is not in the new part."""
    spaces = {_space(element.tag), *allowed}
    for e in element.iter():
        for name in list(e.attrib):
            if name.startswith("{") and _space(name) not in spaces:
                del e.attrib[name]
        for child in list(e):
            if _space(child.tag) not in spaces:
                e.remove(child)
    element.tail = None
    return ET.tostring(element, encoding="unicode")


def _one(tag: str) -> str:
    """A pattern for one element, empty or not, that holds none of its name."""
    return rf"<{tag}\b(?:[^>]*/>|[^>]*>.*?</{tag}\s*>)"


def _find(tag: str, text: str) -> re.Match[str] | None:
    return re.search(_one(tag), text, re.DOTALL)


def _put(text: str, name: str, xml: str, order: Iterable[str]) -> str:
    """`xml` among the children of the element `text` starts with, after those
    that come before `name` in its schema."""
    start = re.match(r"\s*<[^>]*>", text)
    if start is None or start[0].endswith("/>"):
        return text
    at = start.end()
    for before in order:
        if before == name:
            break
        for found in re.finditer(_one(f"w:{before}"), text, re.DOTALL):
            at = max(at, found.end())
    return text[:at] + xml + text[at:]


def _latin(scheme: ET.Element) -> tuple[str, ...]:
    return (
        scheme.get("name", ""),
        *(
            (f.get("typeface", "") if f is not None else "")
            for kind in ("majorFont", "minorFont")
            for f in [scheme.find(f"{{{A}}}{kind}/{{{A}}}latin")]
        ),
    )


FONT_SCHEME = re.compile(_one("a:fontScheme"), re.DOTALL)


def theme_fonts(old: list[ET.Element], root: ET.Element, new: str) -> str:
    """The fonts of the theme of that name, while its two are still those: the
    engine keeps no font of another script, and names Arial for none. `root` is
    the new part, as XML. A theme found leaves `old`: several have a name."""
    found = FONT_SCHEME.search(new)
    now = root.find(f".//{{{A}}}fontScheme")
    if found is None or now is None:
        return new
    for theme in old:
        scheme = theme.find(f".//{{{A}}}fontScheme")
        if (
            scheme is not None
            and theme.get("name", "") == root.get("name", "")
            and _latin(scheme) == _latin(now)
        ):
            old.remove(theme)
            return new[: found.start()] + _text(scheme) + new[found.end() :]
    return new


def slide_table_styles(old: ET.Element, new: str) -> str:
    """Every style, used or not, and which is a new table's."""
    for style in old.findall(f"{{{A}}}tblStyle"):
        identity = re.escape(quoteattr(style.get("styleId", "")))
        text = _text(style)
        pattern = re.compile(
            rf"<a:tblStyle\b[^>]*\bstyleId={identity}[^>]*"
            r"(?:/>|>.*?</a:tblStyle\s*>)",
            re.DOTALL,
        )
        if found := pattern.search(new):
            new = new[: found.start()] + text + new[found.end() :]
        else:
            new = re.sub(
                r"<a:tblStyleLst\b([^>]*?)/>", r"<a:tblStyleLst\1></a:tblStyleLst>", new
            )
            at = new.rindex("</a:tblStyleLst")
            new = new[:at] + text + new[at:]
    default = quoteattr(old.get("def", ""))
    return re.sub(
        r'(<a:tblStyleLst\b[^>]*\bdef=)"[^"]*"', lambda m: m[1] + default, new, count=1
    )


STYLE_ORDER = (
    "name", "aliases", "basedOn", "next", "link", "autoRedefine", "hidden",
    "uiPriority", "semiHidden", "unhideWhenUsed", "qFormat", "locked",
)  # fmt: skip
STYLE = re.compile(r"<w:style\b.*?</w:style\s*>", re.DOTALL)


def _value(element: ET.Element, name: str) -> str:
    child = element.find(f"{{{W}}}{name}")
    return "" if child is None else child.get(f"{{{W}}}val", "")


def word_styles(old: ET.Element, new: str) -> str:
    """The styles of tables, and what else the others say that is not read."""
    before = {
        s.get(f"{{{W}}}styleId", ""): s
        for s in old.findall(f"{{{W}}}style")
        if _value(s, "name")
    }
    there = set(re.findall(r'<w:style\b[^>]*\bw:styleId="([^"]*)"', new))
    allowed = [W14] if f'"{W14}"' in new[:4000] else []

    def is_table(style: ET.Element) -> bool:
        base = _value(style, "basedOn")
        return style.get(f"{{{W}}}type") == "table" and (not base or base in there)

    def put_back(found: re.Match[str]) -> str:
        text = found[0]
        [identity] = re.findall(r'\bw:styleId="([^"]*)"', text[:400]) or [""]
        name = re.search(r'<w:name w:val="([^"]*)"', text)
        style = before.get(identity)
        if style is None or name is None or name[1] != _value(style, "name"):
            return text
        if is_table(style) and 'w:type="table"' in text[:400]:
            return _text(style, *allowed)
        for kind in ("aliases", "autoRedefine", "locked"):
            child = style.find(f"{{{W}}}{kind}")
            if child is not None and f"<w:{kind}" not in text:
                text = _put(text, kind, _text(child), STYLE_ORDER)
        return text

    new = STYLE.sub(put_back, new)
    lost = "".join(
        _text(style, *allowed)
        for identity, style in before.items()
        if identity not in there and is_table(style)
    )
    at = new.rindex("</w:styles")
    return new[:at] + lost + new[at:]


# The children of w:settings, in the order its schema wants.
SETTINGS_ORDER = (
    "writeProtection", "view", "zoom", "removePersonalInformation",
    "removeDateAndTime", "doNotDisplayPageBoundaries", "displayBackgroundShape",
    "printPostScriptOverText", "printFractionalCharacterWidth", "printFormsData",
    "embedTrueTypeFonts", "embedSystemFonts", "saveSubsetFonts", "saveFormsData",
    "mirrorMargins", "alignBordersAndEdges", "bordersDoNotSurroundHeader",
    "bordersDoNotSurroundFooter", "gutterAtTop", "hideSpellingErrors",
    "hideGrammaticalErrors", "activeWritingStyle", "proofState", "formsDesign",
    "attachedTemplate", "linkStyles", "stylePaneFormatFilter",
    "stylePaneSortMethod", "documentType", "mailMerge", "revisionView",
    "trackRevisions", "doNotTrackMoves", "doNotTrackFormatting",
    "documentProtection", "autoFormatOverride", "styleLockTheme",
    "styleLockQFSet", "defaultTabStop", "autoHyphenation",
    "consecutiveHyphenLimit", "hyphenationZone", "doNotHyphenateCaps",
    "showEnvelope", "summaryLength", "clickAndTypeStyle", "defaultTableStyle",
    "evenAndOddHeaders", "bookFoldRevPrinting", "bookFoldPrinting",
    "bookFoldPrintingSheets", "drawingGridHorizontalSpacing",
    "drawingGridVerticalSpacing", "displayHorizontalDrawingGridEvery",
    "displayVerticalDrawingGridEvery", "doNotUseMarginsForDrawingGridOrigin",
    "drawingGridHorizontalOrigin", "drawingGridVerticalOrigin",
    "doNotShadeFormData", "noPunctuationKerning", "characterSpacingControl",
    "printTwoOnOne", "strictFirstAndLastChars", "noLineBreaksAfter",
    "noLineBreaksBefore", "savePreviewPicture", "doNotValidateAgainstSchema",
    "saveInvalidXml", "ignoreMixedContent", "alwaysShowPlaceholderText",
    "doNotDemarcateInvalidXml", "saveXmlDataOnly", "useXSLTWhenSaving",
    "saveThroughXslt", "showXMLTags", "alwaysMergeEmptyNamespace",
    "updateFields", "hdrShapeDefaults", "footnotePr", "endnotePr", "compat",
    "docVars", "rsids", "mathPr", "attachedSchema", "themeFontLang",
    "clrSchemeMapping", "doNotIncludeSubdocsInStats",
    "doNotAutoCompressPictures", "forceUpgrade", "captions",
    "readModeInkLockDown", "smartTagType", "schemaLibrary", "shapeDefaults",
    "doNotEmbedSmartTags", "decimalSymbol", "listSeparator",
)  # fmt: skip
# Of these, the ones x2t does not write and the editor has no command for, and
# that refer to nothing.
CARRIED_SETTINGS = (
    "removePersonalInformation", "removeDateAndTime",
    "doNotDisplayPageBoundaries", "printPostScriptOverText",
    "printFractionalCharacterWidth", "printFormsData", "embedTrueTypeFonts",
    "embedSystemFonts", "saveSubsetFonts", "saveFormsData",
    "alignBordersAndEdges", "bordersDoNotSurroundHeader",
    "bordersDoNotSurroundFooter", "hideSpellingErrors", "hideGrammaticalErrors",
    "formsDesign", "linkStyles", "stylePaneFormatFilter",
    "stylePaneSortMethod", "documentType", "doNotTrackMoves",
    "doNotTrackFormatting", "autoFormatOverride", "styleLockTheme",
    "styleLockQFSet", "summaryLength", "clickAndTypeStyle",
    "drawingGridHorizontalSpacing", "drawingGridVerticalSpacing",
    "displayHorizontalDrawingGridEvery", "displayVerticalDrawingGridEvery",
    "doNotUseMarginsForDrawingGridOrigin", "drawingGridHorizontalOrigin",
    "drawingGridVerticalOrigin", "doNotShadeFormData", "noPunctuationKerning",
    "strictFirstAndLastChars", "noLineBreaksAfter", "noLineBreaksBefore",
    "savePreviewPicture", "doNotValidateAgainstSchema", "saveInvalidXml",
    "ignoreMixedContent", "alwaysShowPlaceholderText",
    "doNotDemarcateInvalidXml", "updateFields", "docVars",
    "doNotIncludeSubdocsInStats", "doNotAutoCompressPictures", "forceUpgrade",
    "captions", "readModeInkLockDown", "doNotEmbedSmartTags",
    "writeProtection", "view", "displayBackgroundShape", "activeWritingStyle",
    "revisionView", "showEnvelope", "defaultTableStyle",
    "bookFoldRevPrinting", "bookFoldPrinting", "bookFoldPrintingSheets",
    "printTwoOnOne", "saveXmlDataOnly", "useXSLTWhenSaving", "saveThroughXslt",
    "showXMLTags", "alwaysMergeEmptyNamespace", "attachedSchema", "smartTagType",
)  # fmt: skip
# And those the editor writes as they never were.
REPLACED_SETTINGS = ("themeFontLang", "zoom", "characterSpacingControl")


def settings(old: ET.Element, new: str) -> str:
    """Of w:settings, what only another program reads."""
    start = re.search(r"<w:settings\b[^>]*>", new)
    if start is None:
        return new
    head, body = new[: start.start()], new[start.start() :]
    for name in CARRIED_SETTINGS:
        kept = old.findall(f"{{{W}}}{name}")
        if kept and f"<w:{name}" not in body:
            xml = "".join(_text(e) for e in kept)
            body = _put(body, name, xml, SETTINGS_ORDER)
    for name in REPLACED_SETTINGS:
        was = old.find(f"{{{W}}}{name}")
        if was is not None and (found := _find(f"w:{name}", body)):
            body = body[: found.start()] + _text(was) + body[found.end() :]
    for setting in old.findall(f"{{{W}}}compat/{{{W}}}compatSetting"):
        name = quoteattr(setting.get(f"{{{W}}}name", ""))
        if f"w:name={name}" not in body and (at := body.find("</w:compat>")) >= 0:
            body = body[:at] + _text(setting) + body[at:]
    resolution = old.find(f"{{{W14}}}defaultImageDpi")
    if resolution is not None and "w14:defaultImageDpi" not in body:
        at = body.rindex("</w:settings")
        if re.search(r'\bmc:Ignorable="[^"]*\bw14\b', start[0]):
            body = body[:at] + _text(resolution) + body[at:]
    return head + body


def _extensions(parent: ET.Element | None, uris: set[str] | None = None) -> str:
    """The extensions that refer to no other part, which are whole by
    themselves: each declares what it holds."""
    if parent is None:
        return ""
    kept = [
        ext
        for ext in parent.findall(f"{{{P}}}extLst/{{{P}}}ext")
        if (uris is None or ext.get("uri") in uris)
        and not any(n.startswith(f"{{{OFFICE}}}") for e in ext.iter() for n in e.attrib)
    ]
    for ext in kept:
        ext.tail = None
    return "".join(ET.tostring(ext, encoding="unicode") for ext in kept)


# The guides of slides and of notes: x2t writes the sections.
GUIDES = {
    "{EFAFB233-063F-42B5-8137-9DF3F51BA10A}",
    "{2D200454-40CA-4A62-9FC3-DE9A4176ACB9}",
}


def presentation_guides(old: ET.Element, new: str) -> str:
    xml = _extensions(old, {u for u in GUIDES if u not in new})
    if not xml:
        return new
    if "<p:extLst>" in new:
        at = new.rindex("</p:extLst>")
        return new[:at] + xml + new[at:]
    at = new.rindex("</p:presentation")
    return new[:at] + f"<p:extLst>{xml}</p:extLst>" + new[at:]


def slide_show(old: ET.Element, new: str) -> str:
    """The colour of the laser pointer, and whether media have controls."""
    xml = _extensions(old.find(f"{{{P}}}showPr"))
    found = re.search(_one("p:showPr"), new, re.DOTALL)
    if not xml or found is None or "extLst" in found[0] or "</p:showPr" not in found[0]:
        return new
    at = new.index("</p:showPr", found.start())
    return new[:at] + f"<p:extLst>{xml}</p:extLst>" + new[at:]


def cell_table_styles(old: ET.Element, new: str) -> str:
    """Which style a new table has, and a new pivot table."""
    styles = old.find(f"{{{X}}}tableStyles")
    if styles is None:
        return new
    for name in ("defaultTableStyle", "defaultPivotStyle"):
        if (value := styles.get(name)) is not None:
            pattern = rf'(<tableStyles\b[^>]*?\b{name}=)"[^"]*"'
            put = quoteattr(value).replace("\\", r"\\")
            new = re.sub(pattern, rf"\g<1>{put}", new, count=1)
    return new


# What a workbook's font says beside what is drawn, and when its children come.
FONT_ORDER = (
    "b", "i", "strike", "condense", "extend", "outline", "shadow", "u",
    "vertAlign", "sz", "color", "name", "family", "charset", "scheme",
)  # fmt: skip
OF_A_TYPEFACE = ("family", "charset")
OF_A_FONT = ("condense", "extend", "outline", "shadow")


def _font(font: ET.Element) -> dict[str, dict[str, str]]:
    return {e.tag.rpartition("}")[2]: dict(e.attrib) for e in font}


def _look(font: dict[str, dict[str, str]]) -> str:
    """What the editor keeps of a font, its colour apart, which it says
    otherwise."""
    kept = [
        (name, sorted(value.items()))
        for name, value in font.items()
        if name not in {*OF_A_TYPEFACE, *OF_A_FONT, "color"}
    ]
    return repr(sorted(kept))


def cell_fonts(old: ET.Element, new: str) -> str:
    """The family and the character set of each typeface, and what is said of a
    font that the editor does not draw, where the file says one thing of all the
    fonts that look like it."""
    found = re.search(_one("fonts"), new, re.DOTALL)
    if found is None:
        return new
    said: dict[tuple[str, str], list[dict[str, str] | None]] = {}
    for element in old.findall(f"{{{X}}}fonts/{{{X}}}font"):
        font = _font(element)
        typeface = font.get("name", {}).get("val", "")
        for name in OF_A_TYPEFACE:
            said.setdefault((name, typeface), []).append(font.get(name))
        for name in OF_A_FONT:
            said.setdefault((name, _look(font)), []).append(font.get(name))

    def put_back(match: re.Match[str]) -> str:
        font = {
            name: {
                k: unescape(v, {"&quot;": '"', "&apos;": "'"})
                for k, v in _attributes(attributes).items()
            }
            for name, attributes in re.findall(r"<(\w+)([^>]*?)/?>", match[1])
        }
        typeface = font.get("name", {}).get("val", "")
        whose = [(name, typeface) for name in OF_A_TYPEFACE]
        whose += [(name, _look(font)) for name in OF_A_FONT]
        for name, of in whose:
            values = said.get((name, of), [])
            first = values[0] if values else None
            if name in font or first is None:
                continue
            if all(value == first for value in values):
                font[name] = first
        order = sorted(font, key=lambda n: (*FONT_ORDER, n).index(n))
        inside = "".join(
            f"<{name}{''.join(f' {k}={quoteattr(v)}' for k, v in font[name].items())}/>"
            for name in order
        )
        return f"<font>{inside}</font>"

    fonts = re.sub(r"<font>(.*?)</font>", put_back, found[0], flags=re.DOTALL)
    return new[: found.start()] + fonts + new[found.end() :]


def cell_styles(old: ET.Element, new: str) -> str:
    return cell_fonts(old, cell_table_styles(old, new))


# Of a sheet's view, what nothing in the editor shows or changes.
VIEW = (
    "windowProtection", "showRuler", "showOutlineSymbols", "defaultGridColor",
    "showWhiteSpace", "colorId", "zoomScaleSheetLayoutView", "zoomScalePageLayoutView",
)  # fmt: skip
AFTER_ERRORS = (
    "smartTags", "drawing", "legacyDrawing", "legacyDrawingHF", "drawingHF",
    "picture", "oleObjects", "controls", "webPublishItems", "tableParts", "extLst",
)  # fmt: skip
AFTER_DATA = re.compile(rf"<(?:{'|'.join(AFTER_ERRORS)})\b|</worksheet\s*>")


def _view(element: str, said: dict[str, str], has: dict[str, str]) -> dict[str, str]:
    """What to put back of a view, or of a sheet's format."""
    if element == "sheetFormatPr":
        return {n: said[n] for n in ("thickTop", "thickBottom") if n in said}
    put = {n: said[n] for n in VIEW if n in said}
    if said.get("view") == "pageLayout" and has.get("view", "normal") == "normal":
        put["view"] = "pageLayout"
    if said.get("zoomScale", "100") == has.get("zoomScale", "100"):
        put |= {n: said[n] for n in ("zoomScaleNormal",) if n in said}
    return put


def _attributes(tag: str) -> dict[str, str]:
    return dict(re.findall(r' ([\w:]+)="([^"]*)"', tag))


def _errors(old: str, rest: str) -> str:
    end = max(old.rfind("</sheetData>"), old.find("<sheetData/>"), 0)
    at = max(rest.rfind("</sheetData>"), 0)
    errors = re.search(_one("ignoredErrors"), old[end:], re.DOTALL)
    after = AFTER_DATA.search(rest, at)
    if errors is None or after is None or "extLst" in errors[0]:
        return rest
    if "<ignoredErrors" in rest[at:]:
        return rest
    return rest[: after.start()] + errors[0] + rest[after.start() :]


def sheet(old: str, new: str) -> str:
    """Of a sheet, its view's settings and the errors Excel is to ignore. Both
    are text, and looked at before and after the cells only: there may be a
    million of them."""
    data = new.find("<sheetData")
    if f'xmlns="{X}"' not in old[:2000] or data < 0:
        return new
    head, rest = new[:data], new[data:]
    was = old[: max(old.find("<sheetData"), 0)]
    for element in ("sheetView", "sheetFormatPr"):
        tags = [re.search(rf"<{element}\b[^>]*>", text) for text in (was, head)]
        if tags[0] is None or tags[1] is None:
            continue
        has = _attributes(tags[1][0])
        put = {**has, **_view(element, _attributes(tags[0][0]), has)}
        if put != has:
            close = "/>" if tags[1][0].endswith("/>") else ">"
            tag = "".join(f' {k}="{v}"' for k, v in put.items())
            start, end = tags[1].span()
            head = f"{head[:start]}<{element}{tag}{close}{head[end:]}"
    return head + _errors(old, rest)


# Of a name and of a table, what nothing in the editor shows or changes.
OF_A_NAME = (
    "comment", "customMenu", "description", "help", "statusBar", "function",
    "vbProcedure", "xlm", "functionGroupId", "shortcutKey", "publishToServer",
    "workbookParameter",
)  # fmt: skip
OF_A_TABLE = ("comment", "headerRowCellStyle", "dataCellStyle", "totalsRowCellStyle")


def _said(tag: str, names: tuple[str, ...], said: dict[str, str]) -> str:
    """The opening tag, with what was said of it and is not."""
    has = _attributes(tag)
    put = "".join(f' {n}="{said[n]}"' for n in names if n in said and n not in has)
    return re.sub(r"(/?>)$", rf"{put.replace(chr(92), chr(92) * 2)}\1", tag)


# Of the workbook's own elements, the same.
OF_A_BOOK = {
    "workbookPr": (
        "showObjects", "showBorderUnselectedTables", "filterPrivacy",
        "promptedSolutions", "showInkAnnotation", "backupFile",
        "saveExternalLinkValues", "allowRefreshQuery", "publishItems",
        "checkCompatibility", "autoCompressPictures", "refreshAllConnections",
        "defaultThemeVersion",
    ),
    "workbookProtection": (
        "workbookPasswordCharacterSet", "revisionsPassword",
        "revisionsPasswordCharacterSet", "lockRevision", "revisionsAlgorithmName",
        "revisionsHashValue", "revisionsSaltValue", "revisionsSpinCount",
    ),
    "fileSharing": ("reservationPassword",),
    "workbookView": (
        "minimized", "showSheetTabs", "tabRatio", "autoFilterDateGrouping",
    ),
}  # fmt: skip


# What Excel says it reckons with; x2t writes the slicers.
OF_THE_WORKBOOK = (
    "{79F54976-1DA5-4618-B147-4CDE4B953A38}",
    "{140A7094-0E35-4892-8432-C4D2E57EDEB5}",
    "{B58B0392-4F1F-4190-BB64-5DF3571DCE5F}",
    "{D14903EA-33C4-47F7-8F05-3474C54BE107}",
)


def _of_the_workbook(new: str, root: ET.Element) -> str:
    kept = ""
    for ext in root.findall(f"{{{X}}}extLst/{{{X}}}ext"):
        uri = ext.get("uri", "")
        if uri in OF_THE_WORKBOOK and uri not in new:
            ext.tail = None
            kept += ET.tostring(ext, encoding="unicode")
    if not kept:
        return new
    ends = [m.start() for m in re.finditer(r"</extLst\s*>", new)]
    if ends:
        return new[: ends[-1]] + kept + new[ends[-1] :]
    at = new.rindex("</workbook")
    return f"{new[:at]}<extLst>{kept}</extLst>{new[at:]}"


def workbook(old: str, new: str, root: ET.Element) -> str:
    """What is said of the workbook, and of the names it defines."""
    for element, names in OF_A_BOOK.items():
        was, now = (re.search(rf"<{element}\b[^>]*>", text) for text in (old, new))
        if was is not None and now is not None:
            tag = _said(now[0], names, _attributes(was[0]))
            new = new[: now.start()] + tag + new[now.end() :]
    return _of_the_workbook(_defined_names(old, new), root)


def _defined_names(old: str, new: str) -> str:
    tags = [m[0] for m in re.finditer(r"<definedName\b[^>]*>", old)]
    known = {(a.get("name"), a.get("localSheetId")): a for a in map(_attributes, tags)}

    def put_back(match: re.Match[str]) -> str:
        has = _attributes(match[0])
        said = known.get((has.get("name"), has.get("localSheetId")), {})
        return _said(match[0], OF_A_NAME, said)

    return re.sub(r"<definedName\b[^>]*>", put_back, new)


def table(old: str, new: str) -> str:
    """A table, and its columns by their names."""

    def opening(match: re.Match[str]) -> str:
        was = re.search(r"<table\b[^>]*>", old)
        return _said(match[0], OF_A_TABLE, _attributes(was[0])) if was else match[0]

    columns = {
        a.get("name"): a
        for a in map(_attributes, re.findall(r"<tableColumn\b[^>]*>", old))
    }

    def column(match: re.Match[str]) -> str:
        said = columns.get(_attributes(match[0]).get("name"), {})
        return _said(match[0], OF_A_TABLE, said)

    new = re.sub(r"<table\b[^>]*>", opening, new, count=1)
    return re.sub(r"<tableColumn\b[^>]*>", column, new)
