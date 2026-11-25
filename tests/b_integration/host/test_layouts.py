"""Nothing of a document is left out of its pages, however it is laid out."""

from __future__ import annotations

import shutil

import pytest
from support import layouts


# What lost a note, a column or a table before sdkjs 0061, or printed a note
# twice, and a few more.
@pytest.mark.parametrize("seed", [18, 27, 53, 97, 171, 173, 202, 1423])
def test_every_paragraph_and_every_note_is_printed_once(seed):
    if shutil.which("pdftotext") is None:
        pytest.skip("no pdftotext to read the PDF's text layer")
    assert not layouts.check(seed)
