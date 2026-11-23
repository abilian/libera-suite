"""The editors: what differs between Words, Tables, Slides and Diagrams.

Almost nothing does. The bridge, the server, the session, the change log and
the save path are the same code for all four. Six things are not, and they
are all here:

    doctype       what web-apps' api.js maps to an editor directory
    opens         the extensions that land in this editor
    blank         which template File > New starts from
    formats       the fileType ids x2t will write, by the id the editor sends
    save_formats  what the Save As popup offers, in order
    recent_id     what the Recent list files a document under, failing that

Every id in `formats` was **measured**, by converting a blank of that kind to
it and checking a file came out -- the same way the Words table was built. x2t
refuses a fair few that sit right beside the ones it accepts: every legacy
binary format (doc 66, xls 258, ppt 130), the flat-XML ones (xlsx-flat 267,
odp-flat 137, odt-flat 78), Apple's (numbers 269, key 141), and odg (140).
This is what it writes, not what OfficeFileFormats.h declares.

The macro-enabled ids (docm 75, dotm 77, xlsm 261, xltm 263, pptm 133,
ppsm 134) are here for a plain Save, not for Save As: a document's VBA
goes through x2t byte for byte, and without its id a plain Save asked for
a new file in a format that has nowhere to keep it.

A form is a PDF of Euro-Office's own: the `.docx` it was made from, kept
inside it, which the Words editor opens (FORMS). Only its first bytes tell
it from any other PDF, so `choose_for` reads them. Opened, it is filled in,
as every reader of PDFs does; File > New > Form makes one and File > Edit
Form changes one (`session.fills_form`). The PDF editor would fill its
fields in and lose them: x2t saves a form from its .docx, which it leaves
as it was (measured 2026-11-23).

Diagrams is a viewer. x2t refuses every DRAW id -- 16385 and its siblings all
come back rc=88 -- and `document-templates` ships no blank for one, so there
is nothing to save and nothing to create. It opens .vsdx and shows it.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    import pathlib


def _split_exts(names: str) -> frozenset[str]:
    """A readable extension list. Fourteen of them one per line is not."""
    return frozenset(names.split())


@dataclass(frozen=True)
class App:
    """One editor, with the handful of facts that make it that editor."""

    name: str
    title: str
    # What the thing is called, as against what the editor is called: the
    # start window offers a Spreadsheet, not a Tables.
    noun: str
    doctype: str
    ext: str
    opens: frozenset[str]
    formats: dict[int, tuple[str, int]]
    # The id the editor's Recent list files a document under when x2t has no
    # id for its extension. From web-apps' own FileFormat table, not from x2t:
    # matchFileFormat drops an entry outside the editor's range without a
    # word; Diagrams, which x2t writes nothing for, still needs a DRAW id.
    recent_id: int
    save_formats: tuple[tuple[str, str], ...]
    blank: str | None = None
    # Whether x2t turns the document into Editor.bin. The PDF editor reads the
    # PDF itself, so for it the file is copied as it is.
    converted: bool = True

    @property
    def editable(self) -> bool:
        """A viewer has nothing to save, so it offers no formats to save as."""
        return bool(self.save_formats)

    @property
    def ids_by_ext(self) -> dict[str, int]:
        """Extension to the format id that writes it."""
        return dict(self.formats.values())


WORDS = App(
    name="words",
    title="Libera Words",
    noun="Document",
    doctype="word",
    ext="docx",
    opens=_split_exts(
        "docx doc odt rtf txt html htm epub fb2 dotx dot ott md mht xml docm dotm"
    ),
    recent_id=65,
    blank="new.docx",
    formats={
        0: ("docx", 65),
        65: ("docx", 65),
        67: ("odt", 67),
        68: ("rtf", 68),
        69: ("txt", 69),
        70: ("html", 70),
        72: ("epub", 72),
        73: ("fb2", 73),
        75: ("docm", 75),
        76: ("dotx", 76),
        77: ("dotm", 77),
        79: ("ott", 79),
        92: ("md", 92),
        513: ("pdf", 513),
    },
    save_formats=(
        ("Word Document (.docx)", "docx"),
        ("Word Template (.dotx)", "dotx"),
        ("OpenDocument Text (.odt)", "odt"),
        ("OpenDocument Template (.ott)", "ott"),
        ("PDF (.pdf)", "pdf"),
        ("Rich Text Format (.rtf)", "rtf"),
        ("HTML (.html)", "html"),
        ("Markdown (.md)", "md"),
        ("EPUB (.epub)", "epub"),
        ("FictionBook (.fb2)", "fb2"),
        ("Plain Text (.txt)", "txt"),
    ),
)

TABLES = App(
    name="tables",
    title="Libera Tables",
    noun="Spreadsheet",
    doctype="cell",
    ext="xlsx",
    opens=_split_exts("xlsx xls ods csv tsv xlsm xlt xltm xltx fods ots xlsb numbers"),
    recent_id=257,
    blank="new.xlsx",
    formats={
        0: ("xlsx", 257),
        257: ("xlsx", 257),
        259: ("ods", 259),
        260: ("csv", 260),
        261: ("xlsm", 261),
        262: ("xltx", 262),
        263: ("xltm", 263),
        266: ("ots", 266),
        276: ("tsv", 276),
        513: ("pdf", 513),
    },
    save_formats=(
        ("Excel Workbook (.xlsx)", "xlsx"),
        ("Excel Template (.xltx)", "xltx"),
        ("OpenDocument Spreadsheet (.ods)", "ods"),
        ("OpenDocument Template (.ots)", "ots"),
        ("PDF (.pdf)", "pdf"),
        ("Comma-Separated Values (.csv)", "csv"),
        ("Tab-Separated Values (.tsv)", "tsv"),
    ),
)

SLIDES = App(
    name="slides",
    title="Libera Slides",
    noun="Presentation",
    doctype="slide",
    ext="pptx",
    opens=_split_exts("pptx ppt pps ppsx odp pot potm potx ppsm pptm fodp otp key odg"),
    recent_id=129,
    blank="new.pptx",
    formats={
        0: ("pptx", 129),
        129: ("pptx", 129),
        131: ("odp", 131),
        132: ("ppsx", 132),
        133: ("pptm", 133),
        134: ("ppsm", 134),
        135: ("potx", 135),
        136: ("potm", 136),
        138: ("otp", 138),
        513: ("pdf", 513),
    },
    save_formats=(
        ("PowerPoint Presentation (.pptx)", "pptx"),
        ("PowerPoint Template (.potx)", "potx"),
        ("PowerPoint Show (.ppsx)", "ppsx"),
        ("OpenDocument Presentation (.odp)", "odp"),
        ("OpenDocument Template (.otp)", "otp"),
        ("PDF (.pdf)", "pdf"),
    ),
)

DIAGRAMS = App(
    name="diags",
    title="Libera Diagrams",
    noun="Diagram",
    doctype="diagram",
    ext="vsdx",
    opens=frozenset(["vsdx", "vssx", "vstx", "vsdm", "vssm", "vstm"]),
    # FILE_DRAW_VSDX. The Diagrams list takes any of the six DRAW ids and
    # shows each as a .vsdx, so one serves every extension above.
    recent_id=16385,
    # Neither a blank nor formats, so nothing to save: see the module docstring.
    formats={},
    save_formats=(),
)

PDFS = App(
    name="pdfs",
    title="Libera PDF",
    noun="PDF",
    doctype="pdf",
    ext="pdf",
    opens=frozenset(["pdf"]),
    # A PDF saves as itself and as nothing else: x2t replays the change log
    # onto the original and appends the result as an incremental update.
    # Upstream refuses Save As to another editor's format, and so does
    # saving.plan_save.
    formats={0: ("pdf", 513), 513: ("pdf", 513)},
    # FILE_CROSSPLATFORM_PDF, the id the PDF editor's Recent list files a PDF
    # under.
    recent_id=513,
    save_formats=(("PDF (.pdf)", "pdf"),),
    converted=False,
)

FORMS = App(
    name="forms",
    title="Libera Words",
    noun="Form",
    # Ours alone: web-apps opens a PDF that says isForm in the Words editor
    # whatever the document type, so this only names the kind to the host.
    doctype="form",
    ext="pdf",
    # A .pdf is the PDF editor's unless its content says form: choose_for.
    opens=frozenset(),
    # AVS_OFFICESTUDIO_FILE_DOCUMENT_OFORM_PDF: x2t writes the PDF with its
    # fields, and the .docx inside it again.
    formats={0: ("pdf", 87), 87: ("pdf", 87)},
    recent_id=87,
    save_formats=(("PDF (.pdf)", "pdf"),),
    blank="new.pdf",
)

ALL = (WORDS, TABLES, SLIDES, DIAGRAMS, PDFS, FORMS)
BY_NAME = {app.name: app for app in ALL}


def choose_for(document: pathlib.Path) -> App:
    """Which editor opens this file.

    Words is the fallback, because it is the one that reads plain text and
    because an unknown extension is far more often a document than a
    spreadsheet.
    """
    ext = document.suffix.lstrip(".").lower()
    if ext == "pdf" and is_form(document):
        return FORMS
    return next((app for app in ALL if ext in app.opens), WORDS)


# What core's format checker looks for (isPdfOformFormatFile), in the first
# 4 KB it reads: after this marker, object 1 names the form's metadata
# before its stream starts.
FORM_START = b"%\xcd\xca\xd2\xa9\r1 0 obj\n<<\n"


def is_form(document: pathlib.Path) -> bool:
    """Whether a PDF is a form of Euro-Office's, which carries the .docx it
    was made from. A file not there yet is no form."""
    try:
        with document.open("rb") as f:
            head = f.read(4096)
    except FileNotFoundError:
        return False
    start = head.find(FORM_START)
    if start < 0:
        return False
    rest = head[start + len(FORM_START) :]
    meta, stream = rest.find(b"ONLYOFFICEFORM"), rest.find(b"stream\r\n")
    return 0 <= meta < stream


def is_document(path: pathlib.Path) -> bool:
    """Whether one of the editors opens this file: what a drop opens in a
    window rather than handing to the document it was dropped on."""
    ext = path.suffix.lstrip(".").lower()
    return any(ext in app.opens for app in ALL)
