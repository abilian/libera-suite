"""A slideshow on Windows fills the screen, menu bar included."""

from __future__ import annotations

from dataclasses import dataclass, field

import pytest

from libera.host.window.win32 import show_fullscreen


@dataclass
class Control:
    """A WinForms control, as far as pythonnet shows it: its .NET type's name."""

    kind: str
    Visible: bool = True

    def GetType(self) -> Control:
        return self

    @property
    def Name(self) -> str:
        return self.kind


@dataclass
class Form:
    """pywebview's BrowserForm: its own flag and toggle, and its controls."""

    is_fullscreen: bool = False
    toggles: int = 0
    Controls: list[Control] = field(
        default_factory=lambda: [Control("MenuStrip"), Control("WebView2")]
    )

    def toggle_fullscreen(self) -> None:
        self.toggles += 1
        self.is_fullscreen = not self.is_fullscreen

    def visible(self, kind: str) -> bool:
        return next(c.Visible for c in self.Controls if c.kind == kind)


def test_full_screen_hides_the_menu_bar_and_nothing_else():
    form = Form()
    show_fullscreen(form, on=True)
    assert form.is_fullscreen
    assert not form.visible("MenuStrip")
    assert form.visible("WebView2")


def test_leaving_full_screen_brings_the_menu_bar_back():
    form = Form()
    show_fullscreen(form, on=True)
    show_fullscreen(form, on=False)
    assert not form.is_fullscreen
    assert form.visible("MenuStrip")


@pytest.mark.parametrize("on", [True, False])
def test_asking_for_the_state_it_is_in_toggles_nothing(on: bool):
    """sdkjs says on and off, and pywebview has only a toggle: asked twice,
    a toggle would have left the slideshow on leaving it."""
    form = Form(is_fullscreen=on)
    show_fullscreen(form, on=on)
    assert form.toggles == 0
    assert form.is_fullscreen == on
