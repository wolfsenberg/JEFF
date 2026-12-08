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
| Counts | The README says ~138k neurons and ~5M connections. **Measured:** the parquet at commit `72b04ce` has **15,091,983** neuron-to-neuron rows (columns: pre/post root ID and index, synapse count, excitatory flag). |
| Not included | Cell-type labels. The repo does not say which neurons are Kenyon cells, PNs, MBONs, DANs or central-complex neurons. |

## Cell types: flyconnectome/flywire_annotations

| | |
|---|---|
| Version | v3.2.0, commit `a83b277` (FlyWire materialization 783) |
| File | `supplemental_files/Supplemental_file1_neuron_annotations.tsv`, 31.7 MB, sha256 `b214970b…83cd` |
| License | No license file in the repository. Its README asks to cite Berg et al. 2026, Schlegel et al. 2024, Tastekin et al. 2026, Matsliah et al. 2024 and Dorkenwald et al. 2024. JEFF downloads it locally and never redistributes it. |

## What was verified (2026-12-08)

Both files are downloaded by `jeff brain download` from pinned commits and checked against SHA-256. `jeff brain build`
extracts the mushroom body:

| | Count |
|---|---|
| Kenyon cells (annotated) | 5,177 (4,887 receive projection-neuron input) |
| Antennal-lobe projection neurons (annotated) | 685 (319 synapse onto Kenyon cells) |
| PN → KC connections | 27,848, totalling 329,394 synapses (mean 5.7 PN inputs per KC) |
| KC → MBON connections | 62,261 (96 MBONs) |
| DAN → KC connections | 47,404 (331 DANs) |
| APL neurons | 2 (5,194 APL→KC and 5,215 KC→APL connections) |

The mean of 5.7 PN inputs per Kenyon cell agrees with the handful of dendritic "claws" per KC reported in the
literature, which is a sanity check that the extraction is right.

What JEFF does with it is described in the README: the **wiring** is real; the text-to-smell encoding, KC normalisation,
top-k inhibition and habituation weighting are engineered analogies, not a spiking simulation. The upstream spiking
model has not been run on this machine.
