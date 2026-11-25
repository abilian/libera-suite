"""A save keeps every property the schema allows, or it is a known loss.

`tests/support/probes.tsv` is one of everything, made from the schema; what is
lost of it today is `probes_lost.tsv`, apart from what only looks lost, which
`probes_same.tsv` gives the reasons of. A probe lost that is not listed there is
a regression, and one listed there that is kept is a line to take out: both
fail, so the list only gets shorter.

To write the list again:
    LIBERA_PROBES=write pytest tests/b_integration/host/test_every_property.py
"""

from __future__ import annotations

import os
from concurrent.futures import ThreadPoolExecutor
from typing import TYPE_CHECKING

import pytest
from support import probes

from libera.host import convert

if TYPE_CHECKING:
    from pathlib import Path

LISTED = probes.HERE / "probes_lost.tsv"


def known(hosts: frozenset[str]) -> dict[tuple[str, str], str]:
    found = {}
    for line in LISTED.read_text(encoding="utf-8").splitlines():
        host, xml, what = line.split("\t")
        if host in hosts:
            found[host, xml] = what
    return found


def write_down(kind: probes.Kind, lost: dict[tuple[str, str], str]) -> None:
    lines = LISTED.read_text(encoding="utf-8").splitlines() if LISTED.exists() else []
    lines = [line for line in lines if line.split("\t")[0] not in kind.hosts]
    lines += [f"{host}\t{xml}\t{what}".rstrip() for (host, xml), what in lost.items()]
    LISTED.write_text("\n".join(sorted(lines)) + "\n", encoding="utf-8")


@pytest.mark.parametrize("name", probes.KINDS)
def test_a_save_keeps_every_property_but_the_known_losses(
    live_payload, tmp_path: Path, name, monkeypatch
):
    # A property that makes x2t loop costs a minute and its line, not ten.
    monkeypatch.setattr(convert, "X2T_TIMEOUT", 60)
    kind = probes.KINDS[name]
    here = [(i, p) for i, p in enumerate(probes.listed()) if p.host in kind.hosts]
    lost: dict[tuple[str, str], str] = {}

    def of_these(numbered: tuple[int, list[probes.Hosted]]) -> dict[int, str]:
        n, some = numbered
        return probes.lost(kind, some, tmp_path / str(n))

    by_number = dict(here)
    with ThreadPoolExecutor(4) as pool:
        for found in pool.map(of_these, enumerate(kind.together(here))):
            lost |= {
                (by_number[i].host, by_number[i].xml): what
                for i, what in found.items()
                if not probes.only_in_name(by_number[i], what)
            }

    if os.environ.get("LIBERA_PROBES") == "write":
        write_down(kind, lost)

    listed = known(kind.hosts)
    new = [
        f"{xml}: {what}" for (_, xml), what in lost.items() if (_, xml) not in listed
    ]
    kept = [xml for _, xml in listed if (_, xml) not in lost]
    assert new == [], f"{len(new)} properties are lost that were kept"
    assert kept == [], f"{len(kept)} losses are no more: take them out of {LISTED.name}"
