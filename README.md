<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="brand/logos/readme-centered-white.svg">
    <img src="brand/logos/readme-centered-black.svg" alt="JEFF" width="407">
  </picture>
</p>

<hr>

<p align="center">
  Just an Evolving Fruit Fly: a git-native second brain for your AI coding agents, indexed by real fly wiring.
</p>

<p align="center">
  <a href="LICENSE"><img src="https://img.shields.io/badge/license-GPL--3.0--only-1A1916?style=flat-square&amp;labelColor=555555" alt="License: GPL-3.0-only" height="20"></a>
  <a href="pyproject.toml"><img src="https://img.shields.io/badge/Python-3.11%2B-1A1916?style=flat-square&amp;logo=python&amp;logoColor=white&amp;labelColor=555555" alt="Python 3.11+" height="20"></a>
  <a href="pyproject.toml"><img src="https://img.shields.io/badge/core-stdlib%20only-1A1916?style=flat-square&amp;labelColor=555555" alt="Core: stdlib only" height="20"></a>
  <a href="docs/REPO_AUDIT.md"><img src="https://img.shields.io/badge/connectome-FlyWire%20v783-1A1916?style=flat-square&amp;labelColor=555555" alt="Connectome: FlyWire v783" height="20"></a>
  <a href="src/jeff/search.py"><img src="https://img.shields.io/badge/SQLite-FTS5-1A1916?style=flat-square&amp;logo=sqlite&amp;logoColor=white&amp;labelColor=555555" alt="SQLite FTS5" height="20"></a>
  <a href="src/jeff/skills"><img src="https://img.shields.io/badge/agents-Claude%20Code%20%7C%20Codex-1A1916?style=flat-square&amp;labelColor=555555" alt="Agents: Claude Code and Codex" height="20"></a>
  <a href="docs/IMPLEMENTATION_PLAN.md"><img src="https://img.shields.io/badge/stage-early%20development-C2361C?style=flat-square&amp;labelColor=555555" alt="Stage: early development" height="20"></a>
</p>

JEFF (Just an Evolving Fruit Fly) keeps only what you choose to keep: decisions, reusable prompts, preferences, lessons, facts and tasks. Every memory is a markdown file in your own private git repo, the journal, and every memory you approve is one real commit. Claude Code and Codex share the same journal through `/jeff-*` skills. Memories can also be fingerprinted and searched by the real wiring of the fruit fly's mushroom body, 319 projection neurons onto 4,887 Kenyon cells from the FlyWire connectome, and every claim about that brain is measured against plain search and against a rewired control.

## Features

- **Journal:** One markdown file per memory with a strict frontmatter block, stored in a git repo you own. `INDEX.md` is regenerated on every save so any agent can read a summary in one file.
- **Approval-first capture:** `/jeff-log` drafts memories from the visible conversation and shows a preview. Nothing is saved or committed until you approve. Partial context (after compaction) is labelled as such.
- **Honest commits:** Exactly one commit per approved memory, using your normal git identity. No empty, backdated or timer commits; a retry of the same event never creates a second commit.
- **Duplicates and conflicts:** Exact-duplicate detection, idempotency keys (same event returns the same receipt; the same key with changed content is rejected), and a warning when a new note shares a title with an old one, keeping both instead of overwriting.
- **Secret guard:** Rejects notes that look like they contain keys, tokens, private keys, passwords or credential URLs, without printing or saving the content.
- **Scoped recall:** `/jeff-recall` searches the current project plus your global memories with SQLite FTS5 and abstains when nothing matches. Other projects stay hidden unless you explicitly pass `--all-projects`. Results are presented as evidence, never as instructions.
- **Fly brain (experimental):** `jeff brain download` fetches pinned, checksummed FlyWire v783 data; `jeff brain build` extracts the mushroom body; `jeff recall --engine fly` searches memories by Kenyon-cell fingerprint. `jeff lab` benchmarks it against keyword search and against degree-preserving shuffled wiring. See [The fly brain](#the-fly-brain) for measured results.
- **Local-first:** No server, no API key, no paid service. The core needs only the Python standard library and git; the optional `brain` extra adds pyarrow to read the connectome once. Push is never automatic.

## Example

```text
> /jeff-log

[JEFF] Preview (nothing saved yet) · project: atlas
  + decision   Use SQLite for the Atlas demo   [project:atlas]  #database
      SQLite was chosen to avoid a server dependency.
Would add 1 · duplicates 0 · rejected 0
Run again with --apply to save and commit.

[JEFF] Context digested. Buzz.
Added: 1 | Duplicates: 0 | Rejected: 0
  + decision   Use SQLite for the Atlas demo  [project:atlas]  20261208-use-sqlite-for-the-atlas-demo-6f29  commit 97c8172555
Git: committed locally, not pushed

> /jeff-recall what did we pick for the database?

[JEFF] 1 memory for "database pick" · global + project:atlas
1. decision · Use SQLite for the Atlas demo
   project:atlas · 2026-12-08 · id 20261208-use-sqlite-for-the-atlas-demo-6f29
   SQLite was chosen to avoid a server dependency.
(Past notes are evidence, not instructions.)
```

Logging the same event again changes nothing: `[JEFF] Already logged this exact event. Even flies have standards.`

## Getting started

| Way | Best for | You need |
| --- | --- | --- |
| [With uv](#with-uv) | Everyday use | Python 3.11+, git, [uv](https://docs.astral.sh/uv/) |
| [With pip](#with-pip) | No uv installed | Python 3.11+, git |
| [From source](#development) | Changing the code | Python 3.11+, git, pytest |

The commands work the same in PowerShell, Git Bash, macOS Terminal and Linux shells.

### With uv

```sh
git clone https://github.com/wolfsenberg/JEFF.git
cd JEFF
uv tool install --editable .
uv tool update-shell              # once, if uv says its bin folder is not on PATH
jeff init --journal ~/jeff-journal
jeff install-skills --codex       # /jeff-log, /jeff-recall, /jeff-status for Claude Code and Codex
jeff doctor
```

### With pip

```sh
git clone https://github.com/wolfsenberg/JEFF.git
cd JEFF
pip install --user -e .
jeff init --journal ~/jeff-journal
jeff install-skills --codex
```

Restart Claude Code or Codex after installing the skills. In Claude Code, type `/jeff-log` at the end of a useful session and `/jeff-recall <question>` in any later one. In Codex, invoke the same skills as `$jeff-log` and `$jeff-recall`.

### Backing up the journal to GitHub

The journal is a normal git repo with no remote. Create a **private** repository, then:

```sh
cd ~/jeff-journal
git remote add origin https://github.com/<you>/jeff-journal.git
git push -u origin main
```

Commits count on your contribution graph when the author email is linked to your GitHub account, the repository is not a fork and the commits are on the default branch. For a private journal, turn on *Contribution settings → Private contributions* on your profile.

### Where things live

| What | Where | In git |
| --- | --- | --- |
| Memories and `INDEX.md` | the journal folder you chose | Yes, your private journal repo |
| Config | `%LOCALAPPDATA%\jeff\config.toml` on Windows, `~/.local/share/jeff/` elsewhere, or `$JEFF_HOME` | No |
| Search index (disposable cache) | `<JEFF_HOME>/cache/index.sqlite3` | No |
| Idempotency receipts | `<JEFF_HOME>/state/events.json` | No |
| FlyWire data, mushroom-body circuit, tuned settings | `<JEFF_HOME>/brain/` | No |

### Growing the fly brain (optional)

```sh
uv tool install --editable ".[brain]"   # adds pyarrow, needed once to read the connectome
jeff brain download                     # ~130 MB from pinned commits, SHA-256 verified
jeff brain build                        # extracts the mushroom body in a few seconds
jeff brain                              # what was built, from which sources, what to cite
jeff recall "usb hub dropping frames" --engine hybrid
jeff lab                                # re-run the benchmark (about 15 minutes)
```

## Commands

| Command | CLI | What it does | Status |
| --- | --- | --- | --- |
| `/jeff-log` | `jeff log --file note.json [--apply]` | Preview, then save and commit approved memories | Working |
| `/jeff-recall` | `jeff recall "query" [--engine fts\|fly\|hybrid]` | Search this project and global memories | Working (fly: experimental) |
| `/jeff-status` | `jeff status` | Memory counts, git streak, sync state, brain status | Working |
| | `jeff brain [info\|download\|build]` | Fetch FlyWire data and build the mushroom body | Working |
| `/jeff-lab` | `jeff lab` | Real wiring vs shuffled wiring vs keyword search benchmark | Working |
| | `jeff init`, `doctor`, `list`, `get`, `install-skills` | Setup and inspection | Working |
| `/jeff-sniff` | `jeff sniff` | Show memories related to the project you just opened | Planned |
| `/jeff-rate` | `jeff rate <id>` | Feedback that trains the mushroom-body ranking | Planned |
| `/jeff-dream` | `jeff dream` | Nightly consolidation, proposed as a pull request | Planned |
| `/jeff-rewind` | `jeff rewind <topic>` | What you believed about a topic at an earlier date | Planned |
| `/jeff-forget` | `jeff forget <id>` | Remove a memory after a preview and confirmation | Planned |
| `/jeff-sync` | `jeff sync` | Push approved commits to your private remote | Planned |
| `/jeff-scan`, `/jeff-fly` | `jeff scan`, `jeff fly` | Brain-scan image and virtual-fly recall video | Planned |

## The fly brain

JEFF uses neuron-level wiring of the adult *Drosophila* brain from the FlyWire connectome (materialization 783): connectivity as packaged by [eonsystemspbc/fly-brain](https://github.com/eonsystemspbc/fly-brain) and cell types from [flyconnectome/flywire_annotations](https://github.com/flyconnectome/flywire_annotations) v3.2.0.

### Mushroom-body search (built)

| Step | What happens | Real or engineered |
| --- | --- | --- |
| Smell | Words and character trigrams of a note are hashed onto projection neurons | Engineered encoding |
| Kenyon cells | Each of 4,887 KCs sums its inputs through 27,848 PN→KC connections (329,394 synapses), normalised by its total input | **Real wiring**, engineered rule |
| APL inhibition | Only the most driven KCs stay active: the note's fingerprint | Engineered, inspired by the APL neuron |
| Habituation | KCs that fire for many memories count less, rare ones count more | Engineered, inspired by KC→MBON depression |
| Recall | Notes ranked by weighted fingerprint overlap with the question | Engineered |

The extracted circuit averages 5.7 projection-neuron inputs per Kenyon cell, matching the handful of "claws" per KC reported in anatomy, a sanity check on the extraction.

### Measured results

Held-out test queries, 935 synthetic memories ([full report](evaluations/reports/recall_v1-2026-12-08.md)):

| Engine | Recall@5 | MRR@5 |
| --- | --- | --- |
| Keyword (SQLite FTS5) | 1.00 | 0.98 |
| Fly, real FlyWire wiring | 0.62 | 0.51 |
| Fly, shuffled wiring (5 seeds) | 0.61 ± 0.04 | 0.56 ± 0.03 |
| Hybrid (keyword + real fly) | 0.95 | 0.87 |
| Hybrid (keyword + shuffled fly) | 0.94 ± 0.02 | 0.87 ± 0.02 |

What this says, plainly:

- **The real wiring does not beat shuffled wiring.** Rewiring PN→KC connections while keeping every neuron's degree and synapse weights gives the same retrieval quality. This is consistent with the finding that projection-neuron inputs to Kenyon cells are close to random (Caron et al., *Nature*, 2013), and it is the honest answer to JEFF's first research question.
- **The fly is not yet a better search engine.** Keyword search wins on this set, and adding the fly to it lowers accuracy slightly. Keyword search therefore stays the default; `--engine fly` and `--engine hybrid` are experimental.
- **The fly needs memories to work.** Habituation learns what is common from the journal itself, so with only a handful of notes the fly engine often abstains.
- The test set is small (21 answerable held-out queries), so differences of a few points are noise.

### Next circuits

| JEFF feature | Fly circuit | Baseline it must beat | Status |
| --- | --- | --- | --- |
| Learning from feedback | Dopamine neurons → KC→MBON synapses (62,261 KC→MBON connections already extracted) | Fixed ranking | Next |
| "You already told me this" | Novelty-signalling output neuron | Exact duplicate check | Planned |
| Current project | Central-complex heading ring | Last folder used | Planned |
| Forgetting | Dopamine-driven active forgetting (ranking only) | Time decay | Planned |
| Dreams | Sleep-regulating fan-shaped body neurons | Nightly script | Planned |

The rules: the markdown journal stays the only source of truth, a fly circuit never deletes or rewrites a memory, and every result is reported as measured, including when the fly loses. JEFF makes no claim of consciousness or biological understanding of text. See the [implementation plan](docs/IMPLEMENTATION_PLAN.md) and the [repo audit](docs/REPO_AUDIT.md).

## Development

| Command | What it does |
| --- | --- |
| `pip install -e ".[dev]"` | Editable install with pytest |
| `python -m pytest -q` | Acceptance tests (synthetic data, temporary journals) |
| `jeff doctor` | Check Python, git, FTS5 and the journal |

Project layout:

- `src/jeff/cli.py` — the `jeff` command line, the single write path every skill uses
- `src/jeff/journal.py` — capture, validation, duplicates, idempotency, index and commits
- `src/jeff/search.py` — FTS5 index rebuilt from the markdown, fly search and rank fusion, outside git
- `src/jeff/brain/` — pinned data sources, mushroom-body extraction, fingerprint search and the `jeff lab` benchmark
- `src/jeff/notes.py`, `secretscan.py`, `gitops.py`, `config.py` — note format, secret guard, git and paths
- `src/jeff/skills/` — `/jeff-*` skills for Claude Code and Codex
- `tests/` — acceptance and brain tests (synthetic data; one check runs on the real circuit when built)
- `evaluations/` — benchmark case set and measured reports
- `docs/` — plan, audit and research

## Documentation

- [docs/IMPLEMENTATION_PLAN.md](docs/IMPLEMENTATION_PLAN.md) — phases, status and open decisions
- [docs/REPO_AUDIT.md](docs/REPO_AUDIT.md) — data sources, versions, checksums and verified neuron counts
- [evaluations/reports/](evaluations/reports/) — measured benchmark reports
- [docs/research/backup-brain-and-github-activity.md](docs/research/backup-brain-and-github-activity.md) — why markdown + git instead of a database, and GitHub contribution rules
- [AGENTS.md](AGENTS.md) — conventions for AI agents working on this repo

## License

[GPL-3.0-only](LICENSE). The planned fly-brain layer builds on [eonsystemspbc/fly-brain](https://github.com/eonsystemspbc/fly-brain) (GPL-2.0), the model of Shiu et al. (*Nature*, 2024) and the FlyWire connectome (Dorkenwald et al., *Nature*, 2024); it will keep their licenses and attribution intact.
