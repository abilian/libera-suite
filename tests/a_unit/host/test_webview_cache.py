"""The web view's HTTP cache does not outlive the payload that filled it.

A version from before the server said no-cache left WebKitGTK copies dated
1970, the Flatpak's date, with nothing else to go by: WebKit took them as fresh
for decades and never asked again. After an upgrade the Word editor ran the old
sdk-all-min.js with the new sdk-all.js and never opened a document.
"""

from __future__ import annotations

from libera.host import app


def test_a_cache_another_payload_filled_is_dropped(tmp_path):
    cached = tmp_path / "cache" / "WebKitCache" / "Records" / "old"
    cached.mkdir(parents=True)
    (tmp_path / "cache" / "libera-payload").write_text("0.7.3", encoding="utf-8")

    app.forget_another_payloads_cache(tmp_path, "0.7.4")

    assert not cached.exists()
    assert (tmp_path / "cache" / "libera-payload").read_text(
        encoding="utf-8"
    ) == "0.7.4"


def test_a_cache_no_payload_claims_is_dropped(tmp_path):
    cached = tmp_path / "cache" / "WebKitCache" / "Records" / "old"
    cached.mkdir(parents=True)

    app.forget_another_payloads_cache(tmp_path, "0.7.4")

    assert not cached.exists()


def test_this_payloads_cache_is_kept(tmp_path):
    cached = tmp_path / "cache" / "WebKitCache" / "Records" / "new"
    cached.mkdir(parents=True)
    (tmp_path / "cache" / "libera-payload").write_text("0.7.4", encoding="utf-8")

    app.forget_another_payloads_cache(tmp_path, "0.7.4")

    assert cached.exists()


def test_no_cache_yet_is_a_stamped_empty_one(tmp_path):
    app.forget_another_payloads_cache(tmp_path, "0.7.4")

    assert [p.name for p in (tmp_path / "cache").iterdir()] == ["libera-payload"]
