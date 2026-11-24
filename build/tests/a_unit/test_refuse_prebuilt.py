"""A build takes no third-party library prebuilt, but for what it kept itself."""

from __future__ import annotations

import subprocess
from typing import TYPE_CHECKING

import pytest
from libera_build.repo import REPO

if TYPE_CHECKING:
    from pathlib import Path

FETCHED = "  [OK] {0} fetched from remote\n"
LOCAL = "  [LOCAL] {0}.tar.bz2 copied from this machine's cache\n"


def refused(log: Path) -> subprocess.CompletedProcess[str]:
    script = (REPO / "build" / "engine" / "build.sh").read_text()
    start = script.index("refuse_prebuilt() {")
    function = script[start : script.index("\n}\n", start) + 3]
    return subprocess.run(
        ["sh", "-euc", function + f'refuse_prebuilt "{log}"'],
        capture_output=True,
        text=True,
        check=False,
    )


@pytest.mark.parametrize(
    "printed",
    [
        "",
        "  [OK] boost already present locally, skipping\n",
        LOCAL.format("boost") + FETCHED.format("boost"),
        LOCAL.format("v8-glibc2.35") + FETCHED.format("v8"),
    ],
)
def test_what_this_machine_built_is_taken(tmp_path, printed):
    log = tmp_path / "log"
    log.write_text(printed)

    assert refused(log).returncode == 0


@pytest.mark.parametrize(
    "printed",
    [
        FETCHED.format("icu"),
        LOCAL.format("boost") + FETCHED.format("boost") + FETCHED.format("icu"),
        # Another library's line, whose name ends or begins the same.
        LOCAL.format("myicu") + FETCHED.format("icu"),
        LOCAL.format("icu4c") + FETCHED.format("icu"),
    ],
)
def test_what_came_from_elsewhere_is_refused(tmp_path, printed):
    log = tmp_path / "log"
    log.write_text(printed)

    result = refused(log)

    assert result.returncode == 1
    assert "  icu\n" in result.stderr
    assert "boost" not in result.stderr
