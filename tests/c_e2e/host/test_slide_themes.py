"""The Design tab shows the stock themes, not a row of white cells.

web-apps draws each stock theme's cell from one picture, a column of previews
at sdkjs/common/Images/themes_thumbnail.png, shifted by the cell's
background-position. payload.sh made the themes and never that picture: the
cells were white, only the document's own theme showed, and nothing logged
anything, since a missing background image is not an error.
"""

from __future__ import annotations

import shutil

import pytest

from libera import payload as payload_mod

# What each visible cell shows, in colours: its slice of the picture its CSS
# names, drawn as the cell draws it. A cell with no picture behind it is one
# colour, or none.
CELLS = """async () => {
    const cells = [...document.querySelectorAll('.item-theme')].filter((e) =>
        e.offsetWidth > 0 && getComputedStyle(e).backgroundImage.includes('themes_thumbnail'));
    const colours = [];
    for (const cell of cells) {
        const style = getComputedStyle(cell);
        const picture = new Image();
        picture.src = style.backgroundImage.slice(5, -2);
        try { await picture.decode(); } catch { colours.push(0); continue; }
        const [x, y] = style.backgroundPosition.split(' ').map(parseFloat);
        const canvas = document.createElement('canvas');
        canvas.width = cell.offsetWidth;
        canvas.height = cell.offsetHeight;
        const context = canvas.getContext('2d');
        context.drawImage(picture, x, y);
        const pixels = context.getImageData(0, 0, canvas.width, canvas.height).data;
        const seen = new Set();
        for (let i = 0; i < pixels.length; i += 4) {
            seen.add(pixels.slice(i, i + 4).join());
        }
        colours.push(seen.size);
    }
    return colours;
}"""


@pytest.fixture
def slides(editor_with, tmp_path):
    deck = tmp_path / "deck.pptx"
    shutil.copyfile(payload_mod.resolve().root / "empty" / "new.pptx", deck)
    return editor_with([], deck)


def test_every_stock_theme_in_the_gallery_has_a_preview(slides):
    slides.frame.locator('[data-tab="design"]').first.click()
    slides.frame.wait_for_selector(".item-theme", timeout=60_000)
    colours = slides.frame.evaluate(CELLS)
    assert colours, "the Design tab shows no stock theme"
    # The plainest theme is white with six colour swatches.
    assert all(n > 6 for n in colours), colours
