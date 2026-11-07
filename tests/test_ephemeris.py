"""kairos.ephemeris: download verification. No network: urlopen is replaced with a fake response."""
import io
import urllib.error

import pytest

from kairos import ephemeris as eph


class FakeResponse(io.BytesIO):
    def __init__(self, body, content_length=None):
        super().__init__(body)
        self.headers = {} if content_length is None else {"Content-Length": str(content_length)}


def fake_urlopen(body, content_length=None, exc=None):
    def _open(url, timeout=None):
        if exc is not None:
            raise exc
        return FakeResponse(body, content_length)
    return _open


def leftovers(tmp_path):
    return sorted(p.name for p in tmp_path.iterdir())


def test_download_ok(tmp_path, monkeypatch):
    monkeypatch.setattr(eph.urllib.request, "urlopen", fake_urlopen(b"x" * 100, 100))
    out = eph.download_verified("http://k", tmp_path / "k.bsp", 100)
    assert out.read_bytes() == b"x" * 100
    assert leftovers(tmp_path) == ["k.bsp"]


def test_truncated_transfer_raises_and_cleans_up(tmp_path, monkeypatch):
    monkeypatch.setattr(eph.urllib.request, "urlopen", fake_urlopen(b"x" * 60, 100))
    with pytest.raises(eph.KernelError, match="truncated"):
        eph.download_verified("http://k", tmp_path / "k.bsp", 100)
    assert leftovers(tmp_path) == []


def test_wrong_size_without_header_raises(tmp_path, monkeypatch):
    monkeypatch.setattr(eph.urllib.request, "urlopen", fake_urlopen(b"x" * 60))
    with pytest.raises(eph.KernelError, match="expected 100"):
        eph.download_verified("http://k", tmp_path / "k.bsp", 100)
    assert leftovers(tmp_path) == []


def test_network_error_raises_and_cleans_up(tmp_path, monkeypatch):
    monkeypatch.setattr(eph.urllib.request, "urlopen", fake_urlopen(b"", exc=urllib.error.URLError("blocked")))
    with pytest.raises(eph.KernelError, match="failed"):
        eph.download_verified("http://k", tmp_path / "k.bsp", 100)
    assert leftovers(tmp_path) == []


def test_existing_file_checked_not_downloaded(tmp_path, monkeypatch):
    monkeypatch.setattr(eph, "KERNELS", {"DE440s": ("k.bsp", "http://k", 10)})
    monkeypatch.setattr(eph.urllib.request, "urlopen", fake_urlopen(b"", exc=AssertionError("no download")))
    (tmp_path / "k.bsp").write_bytes(b"y" * 10)
    assert eph.ensure_kernel("DE440s", tmp_path) == tmp_path / "k.bsp"


def test_existing_partial_file_raises(tmp_path, monkeypatch):
    monkeypatch.setattr(eph, "KERNELS", {"DE440s": ("k.bsp", "http://k", 10)})
    (tmp_path / "k.bsp").write_bytes(b"y" * 4)
    with pytest.raises(eph.KernelError, match="expected 10"):
        eph.ensure_kernel("DE440s", tmp_path)


def test_missing_with_download_off_raises(tmp_path):
    with pytest.raises(eph.KernelError, match="not found"):
        eph.ensure_kernel("DE440s", tmp_path, download=False)


def test_unknown_ephemeris_rejected(tmp_path):
    with pytest.raises(eph.KernelError, match="not supported"):
        eph.ensure_kernel("DE421", tmp_path)


def test_de440s_expected_size():
    assert eph.KERNELS["DE440s"][2] == 32_726_016
