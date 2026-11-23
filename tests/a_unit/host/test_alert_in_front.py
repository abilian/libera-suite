"""A question asked before the application runs is one the user can see.

`libera FILE` on a file with unsaved edits looked hung (2026-11-23): AppKit
held the process at activation policy "prohibited", so the question stayed
behind every window, and Ctrl-C waited for a modal loop.
"""

from __future__ import annotations

import signal
import sys

import pytest

from libera.host import app

if sys.platform != "darwin":
    pytest.skip("AppKit", allow_module_level=True)

from libera.host.window import macos


class Application:
    def __init__(self, *, running: bool) -> None:
        self.running = running
        self.calls: list[tuple] = []

    def isRunning(self):
        return self.running

    def setActivationPolicy_(self, policy):
        self.calls.append(("policy", policy))

    def activateIgnoringOtherApps_(self, yes):
        self.calls.append(("activate", yes))


@pytest.fixture
def alerts(monkeypatch):
    """The alert answered at once, saying what state it was shown in."""

    def ask(application):
        shown = []

        class Alert:
            def alloc(self):
                return self

            def init(self):
                return self

            def __getattr__(self, _name):
                return lambda *_: None

            @staticmethod
            def runModal():
                shown.append((list(application.calls), signal.getsignal(signal.SIGINT)))
                return macos.NS_ALERT_FIRST_BUTTON

        class Shared:
            @staticmethod
            def sharedApplication():
                return application

        monkeypatch.setattr(macos.AppKit, "NSAlert", Alert())
        monkeypatch.setattr(macos.AppKit, "NSApplication", Shared)
        macos.ask(macos.Question("Recover?", "Or not.", yes="Yes", no="No"), None)
        return shown[0]

    return ask


def test_before_the_application_runs_it_comes_to_the_front(alerts):
    before = signal.getsignal(signal.SIGINT)
    calls, interrupt = alerts(Application(running=False))
    regular = macos.AppKit.NSApplicationActivationPolicyRegular
    assert calls == [("policy", regular), ("activate", True)]
    assert interrupt is signal.SIG_DFL
    assert signal.getsignal(signal.SIGINT) is before


def test_once_it_runs_it_takes_the_screen_from_nobody(alerts):
    before = signal.getsignal(signal.SIGINT)
    calls, interrupt = alerts(Application(running=True))
    assert calls == []
    assert interrupt is before


def test_the_toolkit_is_prepared_before_a_document_can_ask(monkeypatch, tmp_path):
    """prepare() names the application, which the alert would otherwise make."""
    order = []

    class StopError(Exception):
        pass

    def begin(*_):
        order.append("open")
        raise StopError

    monkeypatch.setattr(app.native, "prepare", lambda: order.append("prepare"))
    monkeypatch.setattr(app.opening, "begin_opening", begin)
    monkeypatch.setattr(app, "listen_for_drops", lambda: None)
    monkeypatch.setattr(app.fonts, "choose", lambda _layout: None)
    monkeypatch.setattr(app.server, "make_server", lambda *_: FakeServer())
    monkeypatch.setattr(app.hooks, "shell", app.hooks.shell)
    monkeypatch.setattr(app.threading, "excepthook", app.threading.excepthook)
    with pytest.raises(StopError):
        app.run(tmp_path, tmp_path / "work", [tmp_path / "a.docx"])
    assert order == ["prepare", "open"]


class FakeServer:
    def serve_forever(self):
        pass
