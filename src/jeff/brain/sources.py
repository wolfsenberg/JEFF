"""Pinned, checksummed data sources. Downloaded only by an explicit `jeff brain download`."""

from __future__ import annotations

import hashlib
import urllib.request
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class Source:
    name: str
    filename: str
    url: str
    sha256: str
    size: int
    version: str
    license_note: str


SOURCES = (
    Source(
        name="FlyWire neuron annotations",
        filename="neuron_annotations_v3.2.0.tsv",
        url="https://raw.githubusercontent.com/flyconnectome/flywire_annotations/"
        "a83b2776d60d5764cef36b927f5f9679c16c47a2/supplemental_files/Supplemental_file1_neuron_annotations.tsv",
        sha256="b214970b55d2fbe0853bba536fdcb9e28730f4eb7ab06f600491df795da683cd",
        size=31_720_298,
        version="flyconnectome/flywire_annotations v3.2.0 (FlyWire materialization 783)",
        license_note="Cite Berg et al. 2026, Schlegel et al. 2024, Tastekin et al. 2026, Matsliah et al. 2024, Dorkenwald et al. 2024.",
    ),
    Source(
        name="FlyWire connectivity (Shiu et al. model input)",
        filename="connectivity_783.parquet",
        url="https://raw.githubusercontent.com/eonsystemspbc/fly-brain/"
        "72b04ce1436cd2a6d864bfac7d278e3a168a6d4a/data/2025_Connectivity_783.parquet",
        sha256="efeb23fb99098e9c390f6869969b2a121a2ee92c833cfc45ecb2c1d8e1af0347",
        size=100_804_642,
        version="eonsystemspbc/fly-brain @72b04ce, FlyWire 783",
        license_note="fly-brain repository is GPL-2.0; data derived from FlyWire (Dorkenwald et al. 2024). Used as data, kept outside git.",
    ),
)


def sha256_of(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def verify(raw_dir: Path) -> dict[str, str]:
    """Return {filename: 'ok' | 'missing' | 'checksum mismatch'}."""
    out = {}
    for s in SOURCES:
        p = raw_dir / s.filename
        if not p.exists():
            out[s.filename] = "missing"
        elif p.stat().st_size != s.size or sha256_of(p) != s.sha256:
            out[s.filename] = "checksum mismatch"
        else:
            out[s.filename] = "ok"
    return out


def download(raw_dir: Path, log=print) -> None:
    raw_dir.mkdir(parents=True, exist_ok=True)
    for s in SOURCES:
        dest = raw_dir / s.filename
        if dest.exists() and sha256_of(dest) == s.sha256:
            log(f"  = {s.filename} (already verified)")
            continue
        log(f"  ↓ {s.name} ({s.size / 1e6:.0f} MB)")
        tmp = dest.with_suffix(dest.suffix + ".part")
        with urllib.request.urlopen(s.url, timeout=60) as r, tmp.open("wb") as f:
            while chunk := r.read(1 << 20):
                f.write(chunk)
        if sha256_of(tmp) != s.sha256:
            tmp.unlink()
            raise RuntimeError(f"checksum mismatch for {s.filename}; file discarded")
        tmp.replace(dest)
        log(f"  ✓ {s.filename} verified")
