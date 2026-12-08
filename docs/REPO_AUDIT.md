# Repo audit (2026-12-08)

## Workspace

`D:\JEFF` was empty before this build. There was no upstream simulator checked out, so there was nothing to preserve.
JEFF was built from scratch here, and the fly-brain repo was inspected through the GitHub API without cloning it.

## Reference machine

| | |
|---|---|
| OS | Windows 11 |
| CPU / RAM | 10-core laptop CPU, 16 GB RAM |
| GPU | 6 GB NVIDIA laptop GPU |
| Tooling | Python 3.12+, uv, git 2.5x |
| Agents | Claude Code (VS Code), Codex CLI |

If your home folder is itself a git repo (for example a dotfiles repo), JEFF ignores it when detecting the current project.

## Upstream: eonsystemspbc/fly-brain

| | |
|---|---|
| URL | https://github.com/eonsystemspbc/fly-brain |
| License | GPL-2.0 |
| What it is | Whole-brain leaky integrate-and-fire model of the adult fly (Shiu et al., Nature 2024). You activate (Poisson spikes) or silence neurons and get spike times and rates for all neurons. |
| Backends | Brian2 (CPU, reference), Brian2CUDA, PyTorch, NEST GPU, GeNN, Brian2GeNN (separate conda env) |
| Entry point | `main.py` → `code/benchmark.py` |
| Wiring data | `data/2025_Connectivity_783.parquet` (~100 MB, neuron-to-neuron, FlyWire v783), `data/2025_Completeness_783.csv` (~3.5 MB) |
| README counts | ~138k neurons, ~5M connections (connection pairs, not the ~50M individual synapses in the FlyWire paper) |
| Not included | Cell-type labels. The repo does not say which neurons are Kenyon cells, PNs, MBONs, DANs or central-complex neurons. |

## What this means for JEFF's fly-brain layer

- The wiring is at neuron level, so the mushroom-body circuit (PN → KC → MBON, DAN) **is** in the data.
- To find those neurons we need FlyWire cell-type annotations: the public annotation release from the FlyWire
  whole-brain annotation paper (Schlegel et al., Nature 2024), keyed by root ID for v783. Its exact file, license and
  checksum still need verifying before download.
- The model can stimulate chosen neurons and read out spikes. That is enough for the planned experiment:
  encode a note as PN activation, then read the KC fingerprint.
- No biological capability has been verified on this machine yet. Nothing has been downloaded or run.
