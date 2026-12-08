<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="brand/logos/readme-centered-white.svg">
    <img src="brand/logos/readme-centered-black.svg" alt="JEFF" width="407">
  </picture>
</p>

<hr>

<p align="center">
  A git-native second brain for your AI coding agents. One that will run on a real first brain.
</p>

<p align="center">
  <a href="LICENSE"><img src="https://img.shields.io/badge/license-GPL--3.0--only-1A1916?style=flat-square&amp;labelColor=555555" alt="License: GPL-3.0-only" height="20"></a>
  <a href="pyproject.toml"><img src="https://img.shields.io/badge/Python-3.11%2B-1A1916?style=flat-square&amp;logo=python&amp;logoColor=white&amp;labelColor=555555" alt="Python 3.11+" height="20"></a>
  <a href="pyproject.toml"><img src="https://img.shields.io/badge/dependencies-stdlib%20only-1A1916?style=flat-square&amp;labelColor=555555" alt="Dependencies: stdlib only" height="20"></a>
  <a href="src/jeff/search.py"><img src="https://img.shields.io/badge/SQLite-FTS5-1A1916?style=flat-square&amp;logo=sqlite&amp;logoColor=white&amp;labelColor=555555" alt="SQLite FTS5" height="20"></a>
  <a href="src/jeff/skills"><img src="https://img.shields.io/badge/agents-Claude%20Code%20%7C%20Codex-1A1916?style=flat-square&amp;labelColor=555555" alt="Agents: Claude Code and Codex" height="20"></a>
  <a href="docs/IMPLEMENTATION_PLAN.md"><img src="https://img.shields.io/badge/stage-early%20development-C2361C?style=flat-square&amp;labelColor=555555" alt="Stage: early development" height="20"></a>
</p>

JEFF (Joint Experiential Fly Framework) keeps only what you choose to keep: decisions, reusable prompts, preferences, lessons, facts and tasks. Every memory is a markdown file in your own private git repo, the journal, and every memory you approve is one real commit. Claude Code and Codex share the same journal through `/jeff-*` skills. The next stage indexes those memories with the real wiring of the fruit fly's mushroom body, taken from the FlyWire connectome, and measures it honestly against plain search.

## Features

- **Journal:** One markdown file per memory with a strict frontmatter block, stored in a git repo you own. `INDEX.md` is regenerated on every save so any agent can read a summary in one file.
- **Approval-first capture:** `/jeff-log` drafts memories from the visible conversation and shows a preview. Nothing is saved or committed until you approve. Partial context (after compaction) is labelled as such.
- **Honest commits:** Exactly one commit per approved memory, using your normal git identity. No empty, backdated or timer commits; a retry of the same event never creates a second commit.
- **Duplicates and conflicts:** Exact-duplicate detection, idempotency keys (same event returns the same receipt; the same key with changed content is rejected), and a warning when a new note shares a title with an old one, keeping both instead of overwriting.
- **Secret guard:** Rejects notes that look like they contain keys, tokens, private keys, passwords or credential URLs, without printing or saving the content.
- **Scoped recall:** `/jeff-recall` searches the current project plus your global memories with SQLite FTS5 and abstains when nothing matches. Other projects stay hidden unless you explicitly pass `--all-projects`. Results are presented as evidence, never as instructions.
- **Local-first:** No server, no API key, no paid service, no dependencies beyond the Python standard library and git. Push is never automatic.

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

## Commands

| Command | CLI | What it does | Status |
| --- | --- | --- | --- |
| `/jeff-log` | `jeff log --file note.json [--apply]` | Preview, then save and commit approved memories | Working |
| `/jeff-recall` | `jeff recall "query"` | Search this project and global memories | Working |
| `/jeff-status` | `jeff status` | Memory counts, git streak, sync state, brain status | Working |
| | `jeff init`, `doctor`, `list`, `get`, `install-skills` | Setup and inspection | Working |
| `/jeff-sniff` | `jeff sniff` | Show memories related to the project you just opened | Planned |
| `/jeff-rate` | `jeff rate <id>` | Feedback that trains the mushroom-body ranking | Planned |
| `/jeff-dream` | `jeff dream` | Nightly consolidation, proposed as a pull request | Planned |
| `/jeff-rewind` | `jeff rewind <topic>` | What you believed about a topic at an earlier date | Planned |
| `/jeff-forget` | `jeff forget <id>` | Remove a memory after a preview and confirmation | Planned |
| `/jeff-sync` | `jeff sync` | Push approved commits to your private remote | Planned |
| `/jeff-lab` | `jeff lab` | Real wiring vs shuffled wiring vs plain search benchmark | Planned |
| `/jeff-scan`, `/jeff-fly` | `jeff scan`, `jeff fly` | Brain-scan image and virtual-fly recall video | Planned |

## The fly brain

The planned engine maps JEFF features onto real circuits of the adult *Drosophila* brain, using neuron-level wiring from the FlyWire connectome (v783) as packaged by [eonsystemspbc/fly-brain](https://github.com/eonsystemspbc/fly-brain):

| JEFF feature | Fly circuit | Baseline it must beat |
| --- | --- | --- |
| Search | Projection neurons → Kenyon cells (sparse fingerprint) | FTS5, plain embeddings, shuffled wiring |
| Learning from feedback | Dopamine neurons → mushroom body output neurons | Fixed ranking |
| "You already told me this" | Novelty-signalling output neuron | Exact duplicate check |
| Current project | Central-complex heading ring | Last folder used |
| Forgetting | Dopamine-driven active forgetting (ranking only) | Time decay |
| Dreams | Sleep-regulating fan-shaped body neurons | Nightly script |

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
- `src/jeff/search.py` — FTS5 index rebuilt from the markdown, outside git
- `src/jeff/notes.py`, `secretscan.py`, `gitops.py`, `config.py` — note format, secret guard, git and paths
- `src/jeff/skills/` — `/jeff-*` skills for Claude Code and Codex
- `tests/` — acceptance tests
- `docs/` — plan, audit and research

## Documentation

- [docs/IMPLEMENTATION_PLAN.md](docs/IMPLEMENTATION_PLAN.md) — phases, status and open decisions
- [docs/REPO_AUDIT.md](docs/REPO_AUDIT.md) — what the fly-brain upstream provides and what it lacks
- [docs/research/backup-brain-and-github-activity.md](docs/research/backup-brain-and-github-activity.md) — why markdown + git instead of a database, and GitHub contribution rules
- [AGENTS.md](AGENTS.md) — conventions for AI agents working on this repo

## License

[GPL-3.0-only](LICENSE). The planned fly-brain layer builds on [eonsystemspbc/fly-brain](https://github.com/eonsystemspbc/fly-brain) (GPL-2.0), the model of Shiu et al. (*Nature*, 2024) and the FlyWire connectome (Dorkenwald et al., *Nature*, 2024); it will keep their licenses and attribution intact.
