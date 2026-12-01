"""Word for Mac, driven by AppleScript: what the gui tests read documents with,
and what the fidelity score's reference PDFs are made with.

    lb fidelity references [ID...] [--out DIR]

Opens each document of the corpus in Word, hides its tracked changes and
comments, and saves it as `<id>.pdf`, for `lb fidelity --ref DIR`. Word is
started hidden once and stopped at the end, so it must not be in use: it is
refused if it is open, and left alone if anything else is opened in it meanwhile.
A few minutes, a second or so for each; run again, it makes what is missing.
SOURCE.json beside the PDFs says which Word made them, and a folder made by
another version is refused, since a reference that moves with Word measures Word.
"""

from __future__ import annotations

import argparse
import datetime as dt
import json
import plistlib
import re
import shutil
import subprocess
import sys
import time
import unicodedata
import zipfile
from pathlib import Path

from libera_build import fidelity

APP = Path("/Applications/Microsoft Word.app")
# Word is sandboxed: anywhere else, opening a file puts up a dialog asking for access.
# Read on import, before a test's home takes the place of the real one.
FOLDER = Path.home() / "Library/Containers/com.microsoft.Word/Data/libera-check"
REFERENCES = fidelity.CACHE / "references" / "word-desktop"
# Quarter seconds without the error reporter before Word is taken as gone.
SETTLED = 12
# One document, opened and saved.
TIMEOUT = 150
# Words shorter than this are in any page, and say nothing.
LONG = 5
# A document's words that must be in its PDF: deletions, hidden text and words
# drawn as pictures are not. Libera's own PDFs of the corpus are the measure.
ENOUGH = 0.5

EXPORT = """
on run argv
    with timeout of 120 seconds
        tell application "Microsoft Word"
            open file name (item 1 of argv) read only true add to recent files false
            set d to active document
            if (full name of d) does not end with (item 3 of argv) then
                error "Word opened " & (full name of d)
            end if
            set print revisions of d to false
            set v to view of active window
            set revisions view of v to revisions view final
            set show revisions and comments of v to false
            save as d file name (item 2 of argv) file format format PDF ¬
                add to recent files false
            return count of documents
        end tell
    end timeout
end run
"""


def is_running() -> bool:
    found = subprocess.run(
        ["pgrep", "-x", "Microsoft Word"], check=False, capture_output=True
    )
    return found.returncode == 0


def stop() -> None:
    """Word 16.95 closes no document for a script, however asked (-1708), and quits
    only with none open ("User cancelled", -128), measured on 2026-11-05. So it is
    stopped, with nothing unsaved in it, read only or saved. Its error reporter then
    says so in a dialog, "A Force Quit was performed", whose OK starts Word again;
    stopping that too takes the dialog away and leaves Word gone."""
    subprocess.run(["pkill", "-TERM", "-x", "Microsoft Word"], check=False)
    deadline = time.monotonic() + 20
    # The reporter comes about three seconds after, and Word waits for it.
    settled = 0
    while settled < SETTLED and time.monotonic() < deadline:
        # By its path: `-x` reads a name cut to 16 characters, and this has 25.
        reporter = subprocess.run(
            ["pkill", "-TERM", "-f", "Microsoft Error Reporting.app"],
            check=False,
            capture_output=True,
        )
        settled = 0 if reporter.returncode == 0 or is_running() else settled + 1
        time.sleep(0.25)
    if is_running():
        # Stuck on a dialog, a Word does not hear the first: nothing of anyone's is in
        # it, since these only start when it is not running.
        subprocess.run(["pkill", "-KILL", "-x", "Microsoft Word"], check=False)
        time.sleep(2)
        subprocess.run(
            ["pkill", "-TERM", "-f", "Microsoft Error Reporting.app"],
            check=False,
            capture_output=True,
        )
    # What a Word that was stopped leaves beside each file, and which holds up the
    # next Word's opening it: it never answered a script again, on 2026-11-05.
    for lock in FOLDER.glob("~$*"):
        lock.unlink()


def version() -> str:
    with (APP / "Contents/Info.plist").open("rb") as plist:
        return str(plistlib.load(plist)["CFBundleShortVersionString"])


# A PDF has Arabic as the shapes of its letters, and Persian's for three of them.
SHAPES = str.maketrans({"\u06cc": "\u064a", "\u06a9": "\u0643", "\u06be": "\u0647"})


def words(text: str) -> set[str]:
    plain = unicodedata.normalize("NFKC", text).translate(SHAPES)
    return set(re.findall(r"\w+", plain))


def lost_words(document: Path, text: str) -> float:
    """The share of a .docx's long words that are not in its PDF's text."""
    with zipfile.ZipFile(document) as docx:
        xml = docx.read("word/document.xml").decode()
    paragraphs = re.findall(r"<w:p[ >].*?</w:p>", xml, re.DOTALL)
    written = " ".join(
        "".join(re.findall(r"<w:t(?: [^>]*)?>([^<]*)</w:t>", p)) for p in paragraphs
    )
    long = {w for w in words(written) if len(w) >= LONG}
    shown = words(text)
    return len(long - shown) / len(long) if long else 0.0


def check(document: Path, pdf: Path) -> str | None:
    """What is wrong with a PDF, read for what it says: a save that reports
    success has written nothing before."""
    if not pdf.is_file():
        return "Word saved no PDF"
    read = subprocess.run(
        ["pdftotext", str(pdf), "-"], capture_output=True, text=True, check=False
    )
    if read.returncode != 0:
        return f"not a PDF that can be read: {read.stderr.strip()}"
    lost = lost_words(document, read.stdout)
    if lost > ENOUGH:
        return f"{lost:.0%} of the document's words are not in the PDF"
    return None


def start() -> None:
    """Word started hidden (`open -g -j`: in the background, with no window in
    sight), once it answers a script. It must not be in use: it is stopped at the
    end."""
    if is_running():
        msg = "Word is open: quit it first, since this starts and stops it"
        raise SystemExit(msg)
    subprocess.run(["open", "-g", "-j", "-a", str(APP)], check=True)
    deadline = time.monotonic() + 60
    while time.monotonic() < deadline:
        asked = subprocess.run(
            [
                "osascript",
                "-e",
                'tell application "Microsoft Word" to count of documents',
            ],
            capture_output=True,
            check=False,
        )
        if asked.returncode == 0:
            return
        time.sleep(0.5)
    msg = "Word did not answer a script in 60 s after it started; see what it shows"
    raise SystemExit(msg)


def export(name: str, document: Path, pdf: Path, opened: int) -> None:
    """Saves the document as a PDF, in the Word `start` started, which then holds
    `opened` documents, this one the last: Word closes none for a script (see `stop`),
    so they stay open until it is stopped. Stops here, with Word as it is, on anything
    unexpected: it may be asking something, or hold a document of the user's."""
    FOLDER.mkdir(parents=True, exist_ok=True)
    copy, made = FOLDER / f"{name}.docx", FOLDER / f"{name}.pdf"
    made.unlink(missing_ok=True)
    shutil.copyfile(document, copy)
    try:
        done = subprocess.run(
            ["osascript", "-e", EXPORT, str(copy), str(made), copy.name],
            capture_output=True,
            text=True,
            timeout=TIMEOUT,
            check=False,
        )
    except subprocess.TimeoutExpired:
        msg = f"{name}: Word did not answer in {TIMEOUT} s; see what it shows, quit it"
        raise SystemExit(msg) from None
    if done.returncode != 0:
        msg = f"{name}: {done.stderr.strip()}; see what Word shows, quit it"
        raise SystemExit(msg)
    found = done.stdout.strip()
    if found != str(opened):
        msg = f"{name}: {found} documents open in Word, not our {opened}; left as it is"
        raise SystemExit(msg)
    wrong = check(document, made)
    if wrong:
        msg = f"{name}: {wrong}"
        raise SystemExit(msg)
    shutil.move(made, pdf)


def read_source(out: Path) -> dict[str, object]:
    """What made the PDFs already in a folder: this Word, or nothing yet."""
    described = out / "SOURCE.json"
    if described.is_file():
        source: dict[str, object] = json.loads(described.read_text(encoding="utf-8"))
        if source["word_build"] != version():
            msg = (
                f"{out}: made by Word {source['word_build']}, and this is {version()};"
                " give another --out, for a whole new set"
            )
            raise SystemExit(msg)
        return source
    if any(out.glob("*.pdf")):
        msg = f"{out}: PDFs with no SOURCE.json, so not made here; give another --out"
        raise SystemExit(msg)
    return {
        "source": "word-desktop",
        "label": "Word for Mac, saved as PDF",
        "word_build": version(),
        "exported_utc": dt.datetime.now(dt.UTC).date().isoformat(),
        "settings": "tracked changes shown as accepted, comments hidden",
        "corpus": fidelity.CORPUS_SHA,
    }


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(
        prog="lb fidelity references",
        description=__doc__,
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    parser.add_argument("ids", nargs="*", metavar="ID", help="only these (t01, a04...)")
    parser.add_argument(
        "--out",
        type=Path,
        default=REFERENCES,
        help=f"where the PDFs go ({REFERENCES})",
    )
    args = parser.parse_args(argv)
    if not APP.is_dir():
        msg = f"{APP} is not there: this drives Word for Mac"
        raise SystemExit(msg)
    if shutil.which("pdftotext") is None:
        msg = "pdftotext is not installed: brew install poppler"
        raise SystemExit(msg)
    corpus = fidelity.fetch_corpus()
    unknown = set(args.ids) - {name for name, _ in corpus}
    if unknown:
        parser.error(f"not in the corpus: {', '.join(sorted(unknown))}")
    args.out.mkdir(parents=True, exist_ok=True)
    # Written before the PDFs: one is never there without what made it.
    (args.out / "SOURCE.json").write_text(
        json.dumps(read_source(args.out), indent=2) + "\n", encoding="utf-8"
    )
    todo = [
        (name, document)
        for name, document in corpus
        if not (args.out / f"{name}.pdf").is_file()
        and (not args.ids or name in args.ids)
    ]
    if todo:
        start()
        for opened, (name, document) in enumerate(todo, 1):
            export(name, document, args.out / f"{name}.pdf", opened)
            print(f"{name}  {args.out / name}.pdf", flush=True)
        stop()
        for name, _ in todo:
            (FOLDER / f"{name}.docx").unlink()
    made = sum((args.out / f"{name}.pdf").is_file() for name, _ in corpus)
    print(f"\n{made} of {len(corpus)} references in {args.out}")
    if made == len(corpus):
        print(f"the score: lb fidelity --ref {args.out}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
