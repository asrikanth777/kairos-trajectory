"""Planetary ephemeris kernel: locate, download and verify.

Baseline ephemeris is JPL DE440s (decided 2026-11-06, CLAUDE.md). There is no fallback: any missing, partial or
wrong-size kernel raises KernelError.

Used by AE443_PorkchopPlots and AE443_LaunchPeriod.
"""
import os
import shutil
import urllib.request
from pathlib import Path

# name -> (file name, URL, expected size in bytes).
# DE440s size: NAIF Content-Length and the local copy, both 32,726,016 bytes (checked 2026-11-06).
KERNELS = {
    "DE440s": ("de440s.bsp",
               "https://naif.jpl.nasa.gov/pub/naif/generic_kernels/spk/planets/de440s.bsp",
               32_726_016),
}

_CHUNK_BYTES = 1 << 20


class KernelError(RuntimeError):
    """Kernel missing, download failed, or file size wrong."""


def _check_size(path, expected_bytes):
    size_bytes = Path(path).stat().st_size
    if size_bytes != expected_bytes:
        raise KernelError(f"{path}: {size_bytes:,} bytes, expected {expected_bytes:,} "
                          f"(partial or wrong file; delete it and re-run)")


def download_verified(url, dest, expected_bytes, timeout_s=60.0):
    """Download url to dest. Writes to '<dest>.part' and renames only after the size checks pass.

    Raises KernelError if the request fails, the byte count differs from the server's Content-Length
    (truncated transfer), or the file is not expected_bytes long. No partial file is left behind.
    """
    dest = Path(dest)
    part = dest.with_name(dest.name + ".part")
    try:
        with urllib.request.urlopen(url, timeout=timeout_s) as resp, open(part, "wb") as f:
            header = resp.headers.get("Content-Length")
            shutil.copyfileobj(resp, f, _CHUNK_BYTES)
        got_bytes = part.stat().st_size
        if header is not None and got_bytes != int(header):
            raise KernelError(f"download of {url} truncated: {got_bytes:,} of {int(header):,} bytes")
        _check_size(part, expected_bytes)
    except KernelError:
        part.unlink(missing_ok=True)
        raise
    except Exception as exc:  # network, HTTP, disk errors
        part.unlink(missing_ok=True)
        raise KernelError(f"download of {url} failed ({type(exc).__name__}: {exc})") from exc
    os.replace(part, dest)
    return dest


def ensure_kernel(name="DE440s", directory=".", download=True, timeout_s=60.0):
    """Return the path to the verified kernel for ephemeris `name` in `directory`.

    An existing file is size-checked and never overwritten. A missing file is downloaded (download=True)
    or raises (download=False). Only names in KERNELS are accepted.
    """
    if name not in KERNELS:
        raise KernelError(f"ephemeris {name!r} not supported; baseline is DE440s (known: {sorted(KERNELS)})")
    fname, url, expected_bytes = KERNELS[name]
    path = Path(directory) / fname
    if path.exists():
        _check_size(path, expected_bytes)
        return path
    if not download:
        raise KernelError(f"{path} not found and download=False; {name} has no fallback")
    print(f"downloading {name} ({expected_bytes / 1e6:.1f} MB) from {url} ...")
    return download_verified(url, path, expected_bytes, timeout_s)
