"""Saving: what a save request means, and doing the save.

The editor never writes a document. A save converts Editor.bin and the change
log it has streamed into a real file, through x2t, wherever the request says
it goes. That destination has been wrong before, so it is decided in one
place, plan_save, before anything touches the disk.
"""

from __future__ import annotations

import logging
import os
import pathlib
import secrets
import shutil
import tempfile
import zipfile
from dataclasses import dataclass, field, replace
from enum import IntEnum
from typing import TYPE_CHECKING

from libera.host import apps, carrying, convert, desktop, hooks, language, locking
from libera.host.session import is_inside

if TYPE_CHECKING:
    from libera.host.session import Session

logger = logging.getLogger(__name__)


class SaveOutcome(IntEnum):
    """What DesktopOfflineAppDocumentEndSave is told, as `error`."""

    SAVED = 0
    # Not saved, with nothing to say: the user cancelled, or it is a viewer.
    DECLINED = 1
    FAILED = 2


class DeclinedError(Exception):
    """The user would rather not save this."""


@dataclass(frozen=True)
class SaveRequest:
    """What the editor asked of a save: a format, 0 for the one the document
    has, and whether it is a Save As or a print.

    Read once from LocalFileSave's body, by `from_body`. The body itself used
    to reach the core as a dict, which a save on close had to fake.
    """

    file_type: int = 0
    save_as: bool = False
    printing: bool = False
    # The document's password as the editor has it, which LocalFileSave is
    # handed with every save: "" for none, a new one after File > Protect.
    # None for a save the editor takes no part in, one on close, which keeps
    # the session's. Out of the repr, so that no log of a request shows it.
    password: str | None = field(default=None, repr=False)

    @classmethod
    def from_body(cls, body: dict) -> SaveRequest:
        """Raises TypeError for a format that is not an id."""
        file_type = body.get("fileType") or 0
        if isinstance(file_type, bool) or not isinstance(file_type, int):
            msg = f"fileType is not a format id: {file_type!r}"
            raise TypeError(msg)
        return cls(
            file_type=file_type,
            save_as="saveas=true" in str(body.get("params") or ""),
            printing=bool(body.get("isPrint")),
            password=None if body.get("password") is None else str(body["password"]),
        )


# A plain Save: the format the document has, where it already is.
PLAIN_SAVE = SaveRequest()


@dataclass(frozen=True)
class Destination:
    """Where a save is going, and in what format.

    `target` is None when nothing is to be copied out of the session before
    asking: a print asks where its PDF goes, every time.
    """

    ext: str
    fmt: int
    target: pathlib.Path | None
    printing: bool
    asks_where: bool

    def to(self, chosen: pathlib.Path, app: apps.App) -> Destination:
        """Where the user chose, in the format its extension names. A print
        stays a PDF, whatever was typed, and a name whose extension names no
        format ("Report 2026.10.31") stays in the one asked for: its ext was
        the typed one, x2t's format the asked one."""
        ext = chosen.suffix.lstrip(".").lower()
        if self.printing or ext not in app.ids_by_ext:
            return replace(self, target=chosen)
        return replace(self, target=chosen, ext=ext, fmt=app.ids_by_ext[ext])


def plan_save(
    request: SaveRequest,
    app: apps.App,
    open_file: pathlib.Path | None,
    *,
    untitled: bool = False,
    locked: bool = False,
) -> Destination:
    """What the editor's save request means, before anything touches the disk.

    All of the deciding and none of the doing, so the rules -- plain Save
    overwrites what is open, Save As asks, Print has no destination at all --
    can be read in one place and tested without a session, a dialog or x2t.

    Print arrives as a PDF save with isPrint set, which is why it is not simply
    "the user chose PDF". It asks where the PDF goes, every time, starting in
    the document's folder: it went into the session's own directory, where
    no one could find it, and which is swept when the session ends.

    `untitled` is a document File > New made: a copy of a blank in our own
    state directory. It is a real file, so plain Save would overwrite it, and
    did -- "saving" a new document where no one could find it, and out of the
    Recent list, which refuses that directory. Its first save asks where.

    `locked` is a document someone else has open, by their lock file. Its file
    is theirs, so every save asks where, as the editor's locked mode promises:
    "you can make changes and save its local copy later".
    """
    requested = request.file_type
    own = open_file.suffix.lstrip(".").lower() if open_file else ""
    # 0 is what the editor sends for a plain Save, meaning the format the
    # document already has. Read as the editor's first format, it saved an
    # .odt, .ods or .csv as a .docx or .xlsx into the session, said it had
    # saved, and left the file itself as it was.
    if requested == 0 and own in app.ids_by_ext:
        ext, fmt = own, app.ids_by_ext[own]
    else:
        ext, fmt = app.formats.get(requested, app.formats[0])
    printing = request.printing
    # Plain Save overwrites the document that is open -- but only if the format
    # still matches it. Asking for .odt from an open .docx is a Save As whether
    # or not the editor said so.
    keeps_open_file = open_file is not None and own == ext
    # A plain Save of a format x2t cannot write (.doc, .xls) can only go to a
    # new file, so it asks where, as Save As does.
    cannot_keep = requested == 0 and open_file is not None and not keeps_open_file
    return Destination(
        ext=ext,
        fmt=fmt,
        target=None
        if printing or untitled or locked or not keeps_open_file
        else open_file,
        printing=printing,
        asks_where=printing or request.save_as or cannot_keep or untitled or locked,
    )


# What a print offers to save as: the PDF it is about to show, nothing else.
PRINT_FORMATS = (("PDF (.pdf)", "pdf"),)


def _ask_where(
    app: apps.App,
    open_file: pathlib.Path | None,
    ext: str,
    *,
    untitled: bool,
    printing: bool,
) -> pathlib.Path | None:
    """The file the user chose to save to, or None: cancelled, or a file
    someone else has open."""
    suggested = f"{open_file.stem if open_file else 'document'}.{ext}"
    # In the document's own folder, as Save As is in every desktop editor;
    # it started wherever the last save went. Not for an untitled document,
    # whose folder is our state directory: there the toolkit chooses.
    start_in = open_file.parent if open_file is not None and not untitled else None
    formats = tuple(
        (language.translate(label), ext)
        for label, ext in (PRINT_FORMATS if printing else app.save_formats)
    )
    chosen = hooks.shell.choose_save_path(suggested, formats, start_in)
    if not chosen:
        logger.info("save cancelled")
        return None
    target = pathlib.Path(chosen)
    if printing and target.suffix.lower() != ".pdf":
        # A PDF whatever was typed: the viewer is about to be handed it.
        target = target.with_name(f"{target.name}.pdf")
    holder = locking.read_owner(target)
    if holder is not None and not holder.is_us():
        # Overwriting a file someone has open loses their work, or ours.
        hooks.shell.tell(
            language.translate("“{name}” is open somewhere else", name=target.name),
            language.translate(
                "{holder} has had it open since {since}. "
                "Save under another name, or once they have closed it.",
                holder=holder.name,
                since=holder.since,
            ),
        )
        return None
    return target


def replace_document(staged: pathlib.Path, target: pathlib.Path) -> None:
    """Put `staged` at `target` in one step: the old document or the new one.

    Copied over in place, the document was emptied and then filled, so a crash
    or a full disk part way through left a truncated file where the good one
    had been. The copy goes beside it first, under a name of its own, and
    replaces it once whole, keeping the old document's permissions, tags and
    other attributes (desktop.replace_file).

    Through a symlink to the file it names, so the link stays a link. Created
    with the mode a new file gets: mkstemp's 0600 would have made every new
    document private.
    """
    target = target.resolve()
    aside = target.with_name(f".{target.name}.{secrets.token_hex(4)}.tmp")
    try:
        with staged.open("rb") as src, aside.open("xb") as dst:
            shutil.copyfileobj(src, dst)
            dst.flush()
            os.fsync(dst.fileno())
        desktop.replace_file(aside, target)
    finally:
        aside.unlink(missing_ok=True)


def _put_in_place(
    session: Session,
    staged: pathlib.Path,
    target: pathlib.Path,
    open_file: pathlib.Path | None,
    *,
    printing: bool,
) -> None:
    """Copy the exported file where it was asked for, and follow it if it was
    a Save As."""
    replace_document(staged, target)
    # A print leaves the session on its document: only Save As moves it.
    if target != open_file and not printing:
        # Save As moves the session onto the new file, once there is one.
        # Moved before the export, a failed Save As left the session pointing
        # at a file never written, where the next plain Save then went. The
        # lock moves with it.
        locking.let_go(session)
        session.write_current_document(target)
        locking.hold(session, target)
        hooks.shell.show_document(session, target)


def _refuses_to_save(session: Session) -> str:
    """Why this session cannot be saved at all, or "" when it can."""
    if not session.editor.editable:
        # A viewer has nothing to write and x2t has no id to write it with.
        return f"{session.editor.title} is a viewer"
    if session.password_asked is not None:
        # Recovered edits of a protected document are decrypted already, and
        # x2t given no password writes them unprotected: not before the
        # password is given (opening._ask_recovered_password).
        return "the document's password is not given yet"
    return ""


def save_document(
    session: Session, request: SaveRequest, *, may_ask: bool = True
) -> dict:
    """Export the document where plan_save says it goes.

    Separate from the request so that closing a window can save without one:
    the editor is not involved, because everything needed is already on disk --
    Editor.bin plus the change log the editor has been streaming as you type.

    The error code, a `SaveOutcome`, goes back through
    DesktopOfflineAppDocumentEndSave, with the path of the file written.

    `may_ask` is False on the GUI thread, where the save panel would wait for
    itself: a save that needs to ask where fails there instead.
    """
    refused = _refuses_to_save(session)
    if refused:
        logger.warning("save refused: %s", refused)
        return {"error": SaveOutcome.DECLINED}
    # The password the save carries is the document's from now on, File >
    # Protect's new one or "" after Delete password; but only once it is on
    # disk. Kept after a cancelled or failed save, the next save, a print or
    # the one on close, wrote it under a password that never took.
    previous = session.password
    if request.password is not None:
        session.password = request.password
    try:
        outcome = _save(session, request, may_ask=may_ask)
    except DeclinedError:
        logger.info("save cancelled: it would make a chart a simpler one")
        outcome = {"error": SaveOutcome.DECLINED}
    if outcome["error"] != SaveOutcome.SAVED:
        session.password = previous
    return outcome


def _drops_password(session: Session, plan: Destination) -> bool:
    """Whether this save writes a protected document in a format with no
    encryption: x2t writes it in clear, exit 0, and says nothing.

    By the format written, not the name typed: a name the toolkit leaves
    without a known suffix is written in the format asked for.
    """
    return bool(session.password) and f".{plan.ext}" not in convert.KEEPS_PASSWORD


def is_signed(path: pathlib.Path) -> bool:
    """Whether a package carries digital signatures, read without running
    anything: their parts, under `_xmlsignatures/` (host.signing)."""
    try:
        with zipfile.ZipFile(path) as package:
            return any(n.startswith("_xmlsignatures/sig") for n in package.namelist())
    except (OSError, zipfile.BadZipFile):
        return False


def _declines(
    plan: Destination, open_file: pathlib.Path | None, *, drops_password: bool
) -> bool:
    """Whether a save stops before x2t runs, which it says in the log."""
    # Asked first, a plain save included: the editor reads whether to offer
    # File > Protect once, as it loads, so a document saved as text still
    # offers it, and a password set there reaches a .txt. With no one to ask,
    # the answer is no.
    if drops_password and (
        plan.target is None or not hooks.shell.confirm_unprotected(plan.target)
    ):
        logger.info("save cancelled: it would drop the password")
        return True
    if open_file is not None and plan.target == open_file and is_signed(open_file):
        # x2t rebuilds the package from Editor.bin and writes no signature.
        # The editor keeps a signed document read-only, and its Edit anyway
        # removes the signatures first; a save that still meets them went
        # around both, and would unsign the document without a word.
        logger.error("save refused: %s is signed", open_file.name)
        hooks.shell.tell(
            language.translate("“{name}” is signed", name=open_file.name),
            language.translate(
                "Saving it would remove its signatures. To edit it, choose "
                "File ▸ Protect ▸ Edit document, which removes them first."
            ),
        )
        return True
    return False


def _save(session: Session, request: SaveRequest, *, may_ask: bool) -> dict:
    """save_document, once the session may be saved and has its password."""
    app = session.editor
    open_file = session.read_current_document()
    untitled = open_file is not None and is_inside(session.scratch, open_file)
    plan = plan_save(
        request, app, open_file, untitled=untitled, locked=session.locked_by is not None
    )
    if plan.asks_where and not may_ask:
        logger.error(
            "save refused: .%s needs asking where, and cannot ask here", plan.ext
        )
        return {"error": SaveOutcome.FAILED}
    # With no one to ask -- `--serve`, the harness -- it goes into the session.
    if plan.asks_where and hooks.shell.windowed:
        chosen = _ask_where(
            app, open_file, plan.ext, untitled=untitled, printing=plan.printing
        )
        if chosen is None:
            return {"error": SaveOutcome.DECLINED}
        plan = plan.to(chosen, app)
    drops_password = _drops_password(session, plan)
    if _declines(plan, open_file, drops_password=drops_password):
        return {"error": SaveOutcome.DECLINED}
    final = _export(session, plan, open_file)
    if final is None:
        # convert has logged what x2t said; the editor is told the save failed.
        logger.error("save -> %s FAILED", plan.target or "the session")
        return {"error": SaveOutcome.FAILED}
    logger.info("save -> %s", final)
    if plan.printing:
        # A PDF nothing opens is a print that did not happen. The one the user
        # chose, which outlives the session; the staged copy, headless.
        opened = desktop.open_externally(final)
        return {
            "error": SaveOutcome.SAVED if opened else SaveOutcome.FAILED,
            "path": str(final),
        }
    if drops_password:
        # The file the window now has open has none. Kept, it went to the
        # next Save As, which gave a .docx a password the user had been told
        # was dropped.
        session.password = ""
    # The file now matches the editor, so there is nothing to recover.
    session.mark_modified(False)
    return {"error": SaveOutcome.SAVED, "path": str(final)}


def _ask_about_charts(
    plan: Destination, open_file: pathlib.Path, staged: pathlib.Path
) -> None:
    """With no one to ask, it is saved as the editor has it."""
    if (
        plan.target is not None
        and hooks.shell.windowed
        and carrying.makes_charts_simpler(open_file, staged)
        and not hooks.shell.confirm_simpler_charts(plan.target)
    ):
        raise DeclinedError


def _export(
    session: Session, plan: Destination, open_file: pathlib.Path | None
) -> pathlib.Path | None:
    """Export, then copy out where the plan says: the file the document went
    to, or None when x2t could not write it.

    Into a directory of this save's own first, so a failure never leaves a
    half-written file where the user's document should be. Of its own, because
    every save shared out/saved.<ext>: an export that wrote nothing found the
    last save's file there and passed, and a save on close during a Cmd-S
    wrote the same path.
    """
    session.out_dir.mkdir(exist_ok=True)
    stem = (open_file.stem if open_file else "document") if plan.printing else "saved"
    aside = pathlib.Path(tempfile.mkdtemp(dir=session.out_dir, prefix="save-"))
    staged = aside / f"{stem}.{plan.ext}"
    try:
        convert.export(session, staged, plan.fmt, open_file, printing=plan.printing)
        if open_file is not None and open_file.is_file():
            carrying.carry_over(open_file, staged)
            _ask_about_charts(plan, open_file, staged)
    except convert.ConversionError:
        shutil.rmtree(aside, ignore_errors=True)
        return None
    except DeclinedError:
        shutil.rmtree(aside, ignore_errors=True)
        raise
    if plan.target is None:
        return staged
    _put_in_place(session, staged, plan.target, open_file, printing=plan.printing)
    shutil.rmtree(aside, ignore_errors=True)
    return plan.target
