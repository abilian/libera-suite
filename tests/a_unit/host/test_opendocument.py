"""The merge of an OpenDocument save with the file that was opened."""

from __future__ import annotations

import io
import re
import zipfile

import pytest

from libera.host import opendocument

URN = "urn:oasis:names:tc:opendocument:xmlns:"
SPACES = " ".join(
    f'xmlns:{p}="{URN}{n}:1.0"'
    for p, n in {
        **{n: n for n in ("office", "style", "text", "table")},
        "draw": "drawing",
        "fo": "xsl-fo-compatible",
        "svg": "svg-compatible",
        "presentation": "presentation",
    }.items()
) + ' xmlns:xlink="http://www.w3.org/1999/xlink" xmlns:of="urn:formula"'  # fmt: skip
LISTING = f'<manifest:manifest xmlns:manifest="{URN}manifest:1.0"/>'


def package(
    body: str, automatic: str = "", named: str = "", kind: str = "text", **parts: bytes
) -> bytes:
    out = io.BytesIO()
    content = (
        f"<office:document-content {SPACES}><office:automatic-styles>{automatic}"
        f"</office:automatic-styles><office:body><office:{kind}>{body}</office:{kind}>"
        "</office:body></office:document-content>"
    )
    styles = (
        f"<office:document-styles {SPACES}><office:styles>{named}</office:styles>"
        "<office:automatic-styles/><office:master-styles/></office:document-styles>"
    )
    with zipfile.ZipFile(out, "w") as z:
        z.writestr("mimetype", "application/vnd.oasis.opendocument.text")
        z.writestr("content.xml", content)
        z.writestr("styles.xml", styles)
        z.writestr("META-INF/manifest.xml", LISTING)
        for name, data in parts.items():
            z.writestr(name.replace("__", "/").replace("_dot_", "."), data)
    return out.getvalue()


def part(data: bytes, name: str = "content.xml") -> str:
    with zipfile.ZipFile(io.BytesIO(data)) as z:
        return z.read(name).decode()


def body(data: bytes) -> str:
    found = re.search(
        r"<office:body><office:\w+>(.*)</office:\w+></office:body>", part(data)
    )
    assert found is not None
    return found[1]


def span(name: str, text: str) -> str:
    return f'<text:span text:style-name="{name}">{text}</text:span>'


def style(name: str, said: str, family: str = "text", more: str = "") -> str:
    return (
        f'<style:style style:name="{name}" style:family="{family}"{more}>'
        f"<style:{family}-properties {said}/></style:style>"
    )


def test_a_save_with_no_edit_is_the_file_that_was_opened():
    original = package("<text:p>one</text:p>", "<!-- kept -->")
    saved = package(
        f"<text:p>{span('T1', 'one')}</text:p>", style("T1", 'fo:color="#000000"')
    )
    renumbered = package(
        f"<text:p>{span('T9', 'one')}</text:p>", style("T9", 'fo:color="#000000"')
    )
    assert opendocument.merge(original, saved, renumbered) == original


OVERLINED = style("T1", 'style:text-overline-style="solid" fo:color="#ff0000"')
RED = style("X1", 'fo:color="#ff0000"')


@pytest.mark.parametrize(
    ("edited", "expected"),
    [
        (
            f"<text:p><text:span>one </text:span>{span('X1', 'tZwo')}<text:span> three</text:span></text:p>",
            f"<text:p>one {span('T1', 'tZwo')} three</text:p>",
        ),
        (
            f"<text:p><text:span>one </text:span>{span('X1', 'two')}<text:span> thrZee</text:span></text:p>",
            f"<text:p>one {span('T1', 'two')} thrZee</text:p>",
        ),
        (
            f"<text:p><text:span>one </text:span>{span('X1', 't')}<text:span> three</text:span></text:p>",
            f"<text:p>one {span('T1', 't')} three</text:p>",
        ),
    ],
)
def test_text_is_put_in_the_run_it_was_typed_in(edited, expected):
    """With what the editor does not know of the run, here its overline."""
    original = package(f"<text:p>one {span('T1', 'two')} three</text:p>", OVERLINED)
    was = f"<text:p><text:span>one </text:span>{span('X1', 'two')}<text:span> three</text:span></text:p>"
    merged = opendocument.merge(original, package(was, RED), package(edited, RED))
    assert body(merged) == expected


def test_a_change_of_look_is_made_to_the_look_there_was():
    original = package(f"<text:p>{span('T1', 'two')}</text:p>", OVERLINED)
    blue = style("X1", 'fo:color="#0000ff"')
    was, edited = (
        package(f"<text:p>{span('X1', 'two')}</text:p>", s) for s in (RED, blue)
    )
    merged = part(opendocument.merge(original, was, edited))
    found = re.findall(r"<style:text-properties ([^>]*)/>", merged)
    assert found[0] == 'style:text-overline-style="solid" fo:color="#ff0000"'
    assert sorted(found[1].split()) == [
        'fo:color="#0000ff"',
        'style:text-overline-style="solid"',
    ]


def test_spaces_tabs_and_breaks_are_told_as_they_are():
    was = "<text:p>a</text:p>"
    edited = (
        '<text:p>a<text:s text:c="2"/><text:tab/>b<text:line-break/><text:s/>c</text:p>'
    )
    merged = opendocument.merge(package(was), package(was), package(edited))
    assert body(merged) == (
        "<text:p>a <text:s/><text:tab/>b<text:line-break/><text:s/>c</text:p>"
    )


def test_paragraphs_come_and_go_and_the_others_stay():
    def lines(*every: str) -> str:
        return "".join(f"<text:p>{e}</text:p>" for e in every)

    original = package(
        '<text:sequence-decls/><text:p text:style-name="Unknown">one</text:p>'
        "<text:soft-page-break/><text:p>two</text:p><text:p>three</text:p>"
    )
    merged = opendocument.merge(
        original,
        package(lines("one", "two", "three")),
        package(lines("one", "new one", "three")),
    )
    assert body(merged) == (
        '<text:sequence-decls/><text:p text:style-name="Unknown">one</text:p>'
        "<text:soft-page-break/><text:p>new one</text:p><text:p>three</text:p>"
    )


def test_a_list_the_editor_cuts_in_pieces_stays_one():
    def item(text: str) -> str:
        return f"<text:list-item><text:p>{text}</text:p></text:list-item>"

    def one(text: str) -> str:
        return f'<text:list text:style-name="X" text:continue-numbering="true">{item(text)}</text:list>'

    original = package(
        f'<text:list text:style-name="L" xml:id="l1">{item("a")}{item("b")}</text:list>'
    )
    merged = opendocument.merge(
        original,
        package(one("a") + one("b")),
        package(one("a") + one("new") + one("bZ")),
    )
    assert body(merged) == (
        f'<text:list text:style-name="L" xml:id="l1">{item("a")}{item("new")}{item("bZ")}</text:list>'
    )


def test_a_cell_is_found_whatever_is_repeated():
    def row(*cells: str, times: int = 1) -> str:
        said = f' table:number-rows-repeated="{times}"' if times > 1 else ""
        return f"<table:table-row{said}>{''.join(cells)}</table:table-row>"

    def cell(text: str = "", times: int = 1, more: str = "") -> str:
        said = f' table:number-columns-repeated="{times}"' if times > 1 else ""
        return f"<table:table-cell{more}{said}>{f'<text:p>{text}</text:p>' if text else ''}</table:table-cell>"

    def sheet(*rows: str) -> str:
        return f'<table:table table:name="S">{"".join(rows)}</table:table>'

    kept = ' table:content-validation-name="v"'
    original = package(
        sheet(row(cell(times=4, more=kept), times=3), row(cell("x"))),
        kind="spreadsheet",
    )
    plain = row(cell(), cell(), cell(times=2))
    was = package(sheet(plain, plain, plain, row(cell("x"))), kind="spreadsheet")
    edited = package(
        sheet(plain, row(cell(), cell("new"), cell(times=2)), plain, row(cell("x"))),
        kind="spreadsheet",
    )
    made = body(opendocument.merge(original, was, edited)).replace(
        "></table:table-cell>", "/>"
    )
    assert made == sheet(
        row(cell(times=4, more=kept)),
        row(cell(more=kept), cell("new", more=kept), cell(times=2, more=kept)),
        row(cell(times=4, more=kept)),
        row(cell("x")),
    ).replace("></table:table-cell>", "/>")


def test_a_shape_the_editor_makes_a_frame_of_stays_a_shape():
    def page(inside: str) -> str:
        return f'<draw:page draw:name="P">{inside}</draw:page>'

    def frame(text: str) -> str:
        return page(
            f'<draw:frame svg:x="1cm"><draw:text-box><text:p>{text}</text:p></draw:text-box></draw:frame>'
        )

    end = '<draw:enhanced-geometry draw:type="cloud"/>'
    shape = page(
        f'<draw:custom-shape svg:x="1cm"><text:p>one</text:p>{end}</draw:custom-shape>'
    )
    merged = opendocument.merge(
        package(shape, kind="presentation"),
        package(frame("one"), kind="presentation"),
        package(frame("onZe"), kind="presentation"),
    )
    assert body(merged) == shape.replace("one", "onZe")


def test_what_was_put_in_comes_with_its_style_and_its_picture():
    picture = '<draw:frame draw:style-name="{}"><draw:image xlink:href="Pictures/a.png"/></draw:frame>'
    original = package(
        f"<text:p>{picture.format('G')}</text:p>",
        style("G", 'fo:border="none"', "graphic"),
        Pictures__a_dot_png=b"mine",
    )
    was = package(
        f"<text:p>{picture.format('G1')}</text:p>",
        style("G1", "", "graphic"),
        Pictures__a_dot_png=b"mine",
    )
    edited = package(
        f"<text:p>{picture.format('G1')}</text:p>"
        '<text:p><draw:frame draw:style-name="G2"><draw:image xlink:href="Pictures/b.png"/>'
        "</draw:frame></text:p>",
        style("G1", "", "graphic") + style("G2", 'fo:padding="1cm"', "graphic"),
        Pictures__a_dot_png=b"mine",
        Pictures__b_dot_png=b"new",
    )
    merged = opendocument.merge(original, was, edited)
    said = part(merged)
    new = re.findall(r'draw:style-name="(\w+)"', body(merged))[1]
    assert re.search(
        rf'style:name="{new}" style:family="graphic"><style:graphic-properties fo:padding="1cm"',
        said,
    )
    assert part(merged, "Pictures/b.png") == "new"
    assert "Pictures/b.png" in part(merged, "META-INF/manifest.xml")


def test_every_prefix_stays_declared():
    """A formula names one in its text, where no reader of XML sees it."""
    was = "<text:p>a</text:p>"
    merged = opendocument.merge(
        package(was), package(was), package("<text:p>b</text:p>")
    )
    assert 'xmlns:of="urn:formula"' in part(merged)


def test_a_style_with_a_name_is_changed_as_it_was():
    named = style("Heading_20_1", 'fo:color="#ff0000" style:text-blinking="true"')
    was, now = (style("Heading1", f'fo:color="#{c}"') for c in ("ff0000", "0000ff"))
    text = "<text:p>a</text:p>"
    merged = opendocument.merge(
        package(text, named=named), package(text, named=was), package(text, named=now)
    )
    found = re.search(r"<style:text-properties ([^>]*)/>", part(merged, "styles.xml"))
    assert found is not None
    assert sorted(found[1].split()) == [
        'fo:color="#0000ff"',
        'style:text-blinking="true"',
    ]


def test_what_was_made_of_the_document_as_it_was_is_not_kept():
    """A signature, which a change breaks, the thumbnail, and how it was laid out."""
    was = "<text:p>a</text:p>"
    original = package(
        was,
        **{
            "META-INF/documentsignatures.xml": b"<s/>",
            "Thumbnails/thumbnail.png": b"t",
            "layout-cache": b"l",
            "settings.xml": b"<kept/>",
        },
    )
    merged = opendocument.merge(original, package(was), package("<text:p>b</text:p>"))
    with zipfile.ZipFile(io.BytesIO(merged)) as z:
        names = set(z.namelist())
    assert names == {
        "mimetype", "content.xml", "styles.xml", "META-INF/manifest.xml", "settings.xml",
    }  # fmt: skip


def test_tracked_changes_are_left_to_the_editor():
    text = "<text:tracked-changes/><text:p>a</text:p>"
    with pytest.raises(opendocument.UnmergeableError):
        opendocument.merge(
            package(text), package("<text:p>a</text:p>"), package("<text:p>b</text:p>")
        )
