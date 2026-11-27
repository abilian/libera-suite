"""Columns and rows are as Excel 365 makes them, on screen and on paper.

Asked of Excel for Windows (note 33, columns.ps1): it counts a column in the
widest digit of the workbook's font rounded to the half point, and not, as the
rule of 2007 does, to the whole pixel. On paper it is the digit itself.
"""

from __future__ import annotations

import zipfile

import pytest

R = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"
MAIN = "http://schemas.openxmlformats.org/spreadsheetml/2006/main"
SHEET = "application/vnd.openxmlformats-officedocument.spreadsheetml"


def workbook(path, font: str, size: int, **sheet: str):
    """A workbook of one sheet in this font, column A ten digits wide; `sheet`
    gives its `rows`, what comes before its columns (`default`) and after its
    cells (`after`), and column A's `width`."""
    styles = (
        f'<styleSheet xmlns="{MAIN}"><fonts count="1"><font><sz val="{size}"/>'
        f'<name val="{font}"/></font></fonts><fills count="1"><fill><patternFill/></fill>'
        '</fills><borders count="1"><border/></borders><cellStyleXfs count="1"><xf/>'
        '</cellStyleXfs><cellXfs count="1"><xf xfId="0"/></cellXfs></styleSheet>'
    )
    worksheet = (
        f'<worksheet xmlns="{MAIN}">{sheet.get("default", "")}<cols><col min="1" max="1"'
        f' width="{sheet.get("width", "10")}" customWidth="1"/></cols><sheetData>'
        f"{sheet.get('rows', '')}</sheetData>{sheet.get('after', '')}</worksheet>"
    )
    with zipfile.ZipFile(path, "w") as z:
        z.writestr(
            "[Content_Types].xml",
            '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
            '<Default Extension="rels" ContentType="application/vnd.openxmlformats-'
            'package.relationships+xml"/><Default Extension="xml" ContentType='
            f'"application/xml"/><Override PartName="/xl/workbook.xml" ContentType='
            f'"{SHEET}.sheet.main+xml"/><Override PartName="/xl/worksheets/sheet1.xml"'
            f' ContentType="{SHEET}.worksheet+xml"/><Override PartName="/xl/styles.xml"'
            f' ContentType="{SHEET}.styles+xml"/></Types>',
        )
        z.writestr(
            "_rels/.rels",
            '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/'
            f'relationships"><Relationship Id="r" Type="{R}/officeDocument"'
            ' Target="xl/workbook.xml"/></Relationships>',
        )
        z.writestr(
            "xl/workbook.xml",
            f'<workbook xmlns="{MAIN}" xmlns:r="{R}"><sheets><sheet name="s" sheetId="1"'
            ' r:id="s"/></sheets></workbook>',
        )
        z.writestr(
            "xl/_rels/workbook.xml.rels",
            '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/'
            f'relationships"><Relationship Id="s" Type="{R}/worksheet" Target='
            f'"worksheets/sheet1.xml"/><Relationship Id="t" Type="{R}/styles"'
            ' Target="styles.xml"/></Relationships>',
        )
        z.writestr("xl/worksheets/sheet1.xml", worksheet)
        z.writestr("xl/styles.xml", styles)
    return path


# Excel's points for a digit on screen (columns.ps1, 2026-11-26), and on paper
# in the printer's dots: at 600 dpi, a whole number of pixels to the em and the
# digit's advance rounded to the dot. In fonts the payload has, or one of the
# same measures.
@pytest.mark.parametrize(
    ("font", "excel", "dots"),
    [
        (("Calibri", 11), 5.5, 47),
        (("Verdana", 10), 6.5, 53),
        (("Times New Roman", 12), 6.0, 50),
        (("Arial", 11), 6.0, 51),
    ],
)
def test_a_column_is_counted_in_half_points(editor_with, tmp_path, font, excel, dots):
    """On paper too, not to the whole pixel: rounded down, a page's columns took
    a column more (xz023), and the half pixel added for that rounding one less
    (xc07)."""
    editor = editor_with([], workbook(tmp_path / "widths.xlsx", *font))
    found = editor.frame.evaluate(
        "() => { const wb = Asc.editor.wb;"
        " return [wb.maxDigitWidth, wb.model.maxDigitWidthForPrint,"
        " wb.getWorksheet(0).getColumnWidth(0, 0),"
        " wb.getWorksheet(0)._getWidthForPrint(0)]; }"
    )
    screen, paper, column, printed = found
    assert screen * 0.75 == pytest.approx(excel)
    assert paper * 600 / 96 == pytest.approx(dots)
    # Excel: 10 characters of 4/3 of those points, in pixels
    assert column == pytest.approx(10 * excel * 4 / 3, abs=1)
    assert printed == pytest.approx(10 * dots * 96 / 600)


TEXT = '<row r="1"><c r="A1" t="inlineStr"><is><t>x</t></is></c></row>'
PRINTED = (
    "() => { const wv = Asc.editor.wb.getWorksheet(0);"
    " wv._calcHeightRow(0, 0); wv._calcHeightRow(0, 1);"
    " return [wv._getHeightForPrint(0) * 0.75, wv._getHeightForPrint(1) * 0.75]; }"
)


# Excel's printed rows, in dots at 600 dpi (printed-rows.ps1, 2026-11-26)
@pytest.mark.parametrize(
    ("font", "dots"),
    [(("Arial", 10), 103), (("Calibri", 11), 121), (("Times New Roman", 12), 126)],
)
def test_a_row_is_printed_as_excel_prints_it(editor_with, tmp_path, font, dots):
    """Fitted again for paper, whatever its height on screen; and so is an empty
    row, unless the sheet's height is its own: not to the pixel."""
    document = workbook(
        tmp_path / "rows.xlsx",
        *font,
        rows=TEXT.replace('r="1"', 'r="1" ht="25"'),
        default='<sheetFormatPr defaultRowHeight="16"/>',
    )
    editor = editor_with([], document)
    printed, empty = editor.frame.evaluate(PRINTED)
    assert printed == pytest.approx(dots * 72 / 600)
    assert empty == pytest.approx(dots * 72 / 600)


def test_an_empty_row_of_a_height_of_its_own_is_printed_at_it(editor_with, tmp_path):
    document = workbook(
        tmp_path / "rows.xlsx",
        "Arial",
        10,
        rows=TEXT,
        default='<sheetFormatPr defaultRowHeight="16" customHeight="1"/>',
    )
    editor = editor_with([], document)
    _, empty = editor.frame.evaluate(PRINTED)
    assert empty == pytest.approx(16)


def test_a_row_in_a_font_excel_was_not_asked_of_keeps_its_height(editor_with, tmp_path):
    document = workbook(
        tmp_path / "rows.xlsx",
        "Helvetica Neue",
        10,
        rows=TEXT.replace('r="1"', 'r="1" ht="25"'),
    )
    editor = editor_with([], document)
    printed, _ = editor.frame.evaluate(PRINTED)
    assert printed == pytest.approx(25)


def test_a_sheet_fitted_to_its_width_leaves_out_headings_it_does_not_print(
    editor_with, tmp_path
):
    """Its scale is the page's width over its columns', the row headings
    counted only where they are printed: Excel's own PDF of xo12 has it at 100 %,
    which the headings made 95 (Arial 11: 80 digits of 51 dots, 652.8 pixels,
    on an A4 page of 659.3)."""
    document = workbook(
        tmp_path / "fitted.xlsx",
        "Arial",
        11,
        rows=TEXT,
        default='<sheetPr><pageSetUpPr fitToPage="1"/></sheetPr>',
        after='<pageMargins left="0.7" right="0.7" top="0.75" bottom="0.75"'
        ' header="0.3" footer="0.3"/><pageSetup paperSize="9" fitToHeight="0"/>',
        width="80",
    )
    editor = editor_with([], document)
    scale = editor.frame.evaluate(
        "() => Asc.editor.wb.getWorksheet(0).calcPrintScale(1, 0)"
    )
    assert scale == 100
