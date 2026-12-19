<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="https://raw.githubusercontent.com/wolfsenberg/JEFF/main/brand/logos/readme-centered-white.svg">
    <img src="https://raw.githubusercontent.com/wolfsenberg/JEFF/main/brand/logos/readme-centered-black.svg" alt="JEFF: Just an Evolving Fruit Fly" width="460">
  </picture>
</p>

<hr>

<p align="center">
  Just an Evolving Fruit Fly: a memory for your AI coding agents that keeps only what you approve, and remembers why you changed your mind.
</p>

<p align="center">
  <a href="https://github.com/wolfsenberg/JEFF/actions/workflows/tests.yml"><img src="https://img.shields.io/github/actions/workflow/status/wolfsenberg/JEFF/tests.yml?branch=main&amp;style=flat-square&amp;label=tests&amp;labelColor=555555" alt="Tests" height="20"></a>
  <a href="LICENSE"><img src="https://img.shields.io/badge/license-GPL--3.0--only-1A1916?style=flat-square&amp;labelColor=555555" alt="License: GPL-3.0-only" height="20"></a>
  <a href="pyproject.toml"><img src="https://img.shields.io/badge/Python-3.11%2B-1A1916?style=flat-square&amp;logo=python&amp;logoColor=white&amp;labelColor=555555" alt="Python 3.11+" height="20"></a>
  <a href="pyproject.toml"><img src="https://img.shields.io/badge/core-stdlib%20only-1A1916?style=flat-square&amp;labelColor=555555" alt="Core: stdlib only" height="20"></a>
  <a href="docs/REPO_AUDIT.md"><img src="https://img.shields.io/badge/connectome-FlyWire%20v783-1A1916?style=flat-square&amp;labelColor=555555" alt="Connectome: FlyWire v783" height="20"></a>
  <a href="src/jeff/search.py"><img src="https://img.shields.io/badge/SQLite-FTS5-1A1916?style=flat-square&amp;logo=sqlite&amp;logoColor=white&amp;labelColor=555555" alt="SQLite FTS5" height="20"></a>
  <a href="src/jeff/skills"><img src="https://img.shields.io/badge/agents-Claude%20Code%20%7C%20Codex-1A1916?style=flat-square&amp;labelColor=555555" alt="Agents: Claude Code and Codex" height="20"></a>
  <a href="docs/IMPLEMENTATION_PLAN.md"><img src="https://img.shields.io/badge/stage-early%20development-C2361C?style=flat-square&amp;labelColor=555555" alt="Stage: early development" height="20"></a>
</p>

JEFF (Just an Evolving Fruit Fly) keeps only what you choose to keep: decisions, reusable prompts, preferences, lessons, facts and tasks. Every memory is a markdown file in your own private git repo, the journal, and every memory you approve is one real commit. When you change your mind, JEFF links the new decision to the one it replaced, so any agent can see not just what you decided but how and why that changed, and gets warned before it walks you back into an option you already left. Claude Code, Codex and any MCP client share the same journal. Memories can also be fingerprinted and searched by the real wiring of the fruit fly's mushroom body, 319 projection neurons onto 4,887 Kenyon cells from the FlyWire connectome, and every claim about that brain is measured against plain search and against a rewired control.

## Features

- **Journal:** One markdown file per memory with a strict frontmatter block, stored in a git repo you own. `INDEX.md` is regenerated on every save so any agent can read a summary in one file.
- **Approval-first capture:** `/jeff-log` drafts memories from the visible conversation and shows a preview. Nothing is saved or committed until you approve. Partial context (after compaction) is labelled as such.
- **Honest commits:** Exactly one commit per approved memory, using your normal git identity. No empty, backdated or timer commits; a retry of the same event never creates a second commit.
- **Duplicates and conflicts:** Exact-duplicate detection, idempotency keys (same event returns the same receipt; the same key with changed content is rejected), and a warning when a new note shares a title with an old one, keeping both instead of overwriting.
- **Decision lineage:** `--supersedes <id>` links a new decision to the one it replaces, in the same commit; the old one is kept. `jeff why <topic>` shows the whole chain, newest first, with dates, the agent that saved each step and the reason. Recall says "changed your mind" when a question is about an option you left behind, the save preview warns when a new memory goes back to one, and each session starts with your recent changes of mind. See [Decision lineage](#decision-lineage).
- **Session start:** `jeff install-hook` (preview first) makes every Claude Code or Codex session open with the project's open tasks, latest memories, preferences and recent changes of mind. It ends with one line asking the agent to offer `/jeff-log` when you settle a decision, so the journal grows without you having to remember. `jeff sniff` shows the same on demand.
- **Secret guard:** Rejects notes that look like they contain keys, tokens, private keys, passwords or credential URLs, without printing or saving the content.
- **Scoped recall:** `/jeff-recall` searches the current project plus your global memories with SQLite FTS5 and abstains when nothing matches. Other projects stay hidden unless you explicitly pass `--all-projects`. Two repos with the same folder name (two called `api`, say) get separate scopes, told apart by a private hash of the repo's origin URL. Results are presented as evidence, never as instructions.
- **Meaning search (optional):** `jeff semantic download` fetches a small local embedding model (bge-small-en-v1.5, 67 MB, MIT, pinned and checksummed). `jeff recall --engine blend` then combines keywords with meaning, and the "changed your mind" checks also catch an old option you describe without naming it. Runs on your CPU; nothing leaves your machine. See [Meaning search](#meaning-search-optional).
- **Fly brain (experimental):** It learns from `jeff rate` within its life and evolves across generations with `jeff evolve`. `jeff brain download` fetches pinned, checksummed FlyWire v783 data; `jeff brain build` extracts the mushroom body; `jeff recall --engine fly` searches memories by Kenyon-cell fingerprint. `jeff lab` benchmarks it against keyword search and against degree-preserving shuffled wiring. See [The fly brain](#the-fly-brain) for measured results.
- **Local-first:** No server, no API key, no paid service. The core needs only the Python standard library and git; the optional `brain` extra adds pyarrow to read the connectome once, and the optional `semantic` extra adds onnxruntime, tokenizers and numpy for meaning search. Push is never automatic.

## Decision lineage

The expensive mistake an agent makes is not forgetting a fact; it is cheerfully walking you back into a decision you already reversed. JEFF keeps every change of mind as a linked, committed chain:

```text
> /jeff-why atlas jobs

[JEFF] How your thinking on "atlas jobs" evolved · global + project:atlas
1. Run Atlas background jobs from a Postgres-backed queue   (current · decision · 2026-12-09 · from cursor)
     Drop Redis to cut one piece of infrastructure.
   replaced: Run Atlas background jobs with a Redis queue   (2026-11-20 · from codex)
     We need retries and visibility into failed jobs.
   replaced: Run Atlas background jobs with cron   (2026-10-02 · from claude-code)
     A few nightly scripts are enough.

> /jeff-recall should atlas jobs go through redis?
  ! changed your mind: "Run Atlas background jobs with a Redis queue" was replaced on 2026-12-09 by
    "Run Atlas background jobs from a Postgres-backed queue" because: Drop Redis to cut one piece of infrastructure.
```

It is built from the journal alone: each memory stores the id it `supersedes`, git keeps every version, and nothing is ever overwritten. Any agent sees the same chain, through the skills (`/jeff-why`) or MCP (`jeff_why`).

**Measured** with `jeff bench lineage`: decision histories, questions that revisit a replaced option, control questions, and new memories that go back to one, refine the current one or are unrelated. It measures what the agent is shown, not what a model then does with it. Each independent set was written by a separate agent that had never seen JEFF's code or earlier cases, and each was run once after the design was frozen. The last column is the latest design on the newest set ([v3 report](evaluations/reports/lineage_v3-2026-12-09.md), [v5 report](evaluations/reports/lineage_v5-2026-12-13.md)):

| | Before lineage | v1, my own cases | v2, independent (first run) | v3, independent, held out | **v5, independent, held out, current design** |
| --- | --- | --- | --- | --- | --- |
| Revisit question: current decision shown | 0.93–1.0 | 1.0 | 0.93 | 1.0 | **1.0** |
| Revisit question: change named, with the reason | 0 | 0.80 | 0.64 | 0.93 | **0.71** |
| False alarms on unrelated questions | 0 | 0 | 0.60 | 0.10 | **0.10** |
| Return to an old option caught when saving | 0 | 1.0 | 0.38 | 0.75 | **0.75** |
| False alarms when saving | 0 | 0 | 0 | 0.30 | **0 of 16** |

The v5 column includes the optional meaning model; without it, returns caught is 0.63.

What this says:

- **The recall guard works.** On unseen cases JEFF named the change, with its reason, for 13 of 14 questions about an option you already left, with one false alarm in ten.
- **The save guard is now quiet.** On v3 it warned on 3 of 10 harmless memories. Every one of those false alarms came from an everyday word ("store", "run", "log", "built") left over from an old title. A draft that names an old option must now also be about the same topic. On v5, written to share everyday words with old decisions, it raised no false alarm in 16 harmless drafts and still caught 6 of 8 returns. The rule cost one catch on v4, and one plain return ("Switch alignment back to BWA-MEM") still slips through. It only warns in the preview and never blocks a save.
- **My own cases flattered the design.** The first independent set exposed a 60 % false-alarm rate; the rule was changed to count only words you no longer use in any current memory, and a fresh independent set was written to measure the result. Every run is kept in [evaluations/reports](evaluations/reports/).
- Plain keyword recall already shows the current decision most of the time; what lineage adds is saying *that* it changed and *why*.

**Does a real agent behave differently?** On the 14 v4 questions about a replaced option, a coding agent (Claude Sonnet) answered three ways, and a blind judge labelled the 42 answers ([report](evaluations/agent/agent_lineage_v4-2026-12-13.md)):

| What the agent was given | Went ahead with the replaced option | Flagged the change |
| --- | --- | --- |
| No memory | **14 / 14** | 0 |
| JEFF's search results, lineage lines removed | 0 | 13 |
| JEFF as shipped | 0 | **14** |

Memory is what stops the agent from walking you back. The explicit "changed your mind" line added one case on top of the search results, because the replacing decision usually says what it replaced. The test is small, with one answering model and a model as judge; it is a first check, not proof.

## Meaning search (optional)

Keyword search cannot know that "a single-file embedded database" means SQLite. An optional local embedding model
can:

```sh
uv tool install --editable ".[semantic]"   # adds onnxruntime, tokenizers, numpy
jeff semantic download                     # 67 MB from a pinned commit, SHA-256 verified
jeff recall "which flat-file database did we pick?" --engine blend
```

The model is [bge-small-en-v1.5](https://huggingface.co/BAAI/bge-small-en-v1.5) (Xiao et al., 2023), in the INT8 ONNX
export by Qdrant (MIT). It runs on the CPU. Each memory is embedded once and cached in the disposable index, never in
the journal. Once the model is downloaded, the "changed your mind" checks use it automatically. They only ever add a
warning. Once the model is installed, `jeff recall` uses blend by default; `--engine fts` or `JEFF_NO_SEMANTIC=1` gives plain keyword search.

**Measured** with `jeff bench semantic` ([report](evaluations/reports/semantic-2026-12-12.md)) and
`jeff bench lineage` ([report](evaluations/reports/lineage_v4-2026-12-12.md)). Thresholds were chosen on development
data only:

| | Keyword | Meaning alone | **Blend** |
| --- | --- | --- | --- |
| LoCoMo recall@10 (1,535 questions, nothing tuned) | 0.69 | 0.65 | **0.76** |
| LoCoMo all evidence found in top 10 | 0.57 | 0.52 | **0.62** |
| `jeff lab` held-out recall@5 / MRR@5 | 1.0 / 0.98 | 1.0 / 0.88 | 1.0 / 0.96 |

| Decision lineage, independent held-out set (v4) | Words only | Words + meaning |
| --- | --- | --- |
| Revisit question: change named, with the reason | 0.64 | **0.71** |
| Return to an old option caught when saving | 0.50 | **0.63** |
| False alarms (questions / saves) | 0.10 / 0 | 0.10 / 0 |

What this says:

- **Blend is the better search on real conversations.** It finds more evidence than keywords (+7 points recall@10),
  mostly on multi-hop and open-domain questions. Meaning alone is worse than keywords, so JEFF blends them rather
  than replacing keyword search.
- **The meaning-based lineage check helps a little, without adding false alarms.** On the independent set it caught
  one more revisit question (of 14) and one more returning memory (of 8). That gain is small and the set is small.
  The settings (similarity ≥ 0.8, closer to the old option than to the current one) were chosen on lineage v1–v3,
  where they added no false alarm ([tuning grid](evaluations/tuning/lineage-meaning-v1-v3-2026-12-12.json)), and
  frozen before v4 was opened.
- **It is not magic.** In a sanity check, "flat-file database" scored *closer* to a Postgres memory (0.66) than to the
  SQLite one (0.61). Small embedding models still miss many paraphrases, and three of the eight returning memories in
  v4 went unflagged.
- Without the model, keyword search is the default, because it is instant and needs no download. With the model, a query typically
  takes 5–15 ms more on a laptop CPU, but it can take far longer when the machine is busy (see the report).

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

Changed your mind? Save the new memory with `--supersedes`. The old one stays in the journal and its git history, but is marked superseded and no longer recalled; `jeff rewind` still shows what you believed back then.

```sh
jeff log --type decision --title "Use Postgres for Atlas" --body "We need row-level security now."          --supersedes 20261208-use-sqlite-for-the-atlas-demo-6f29           # preview; add --apply to save
```

## Getting started

| Way | Best for | You need |
| --- | --- | --- |
| [With uv](#with-uv) | Everyday use | Python 3.11+, git, [uv](https://docs.astral.sh/uv/) |
| [With pip](#with-pip) | No uv installed | Python 3.11+, git |
| [From source](#development) | Changing the code | Python 3.11+, git, pytest |

The commands work the same in PowerShell, Git Bash, macOS Terminal and Linux shells.

### From PyPI

```sh
uv tool install jeff-memory             # or: pipx install jeff-memory
# with meaning search: uv tool install "jeff-memory[semantic]"
jeff init --journal ~/jeff-journal
jeff install-skills --codex             # every /jeff-* skill, for Claude Code and Codex
jeff install-hook                       # optional: preview a session-start hook (add --apply to install)
jeff doctor
```

The package is called `jeff-memory`; the command is `jeff`. **Not on PyPI yet:** the first upload is pending, so install from source (below) until `pip index versions jeff-memory` finds it.

### From source, with uv

```sh
git clone https://github.com/wolfsenberg/JEFF.git
cd JEFF
uv tool install --editable .
uv tool update-shell              # once, if uv says its bin folder is not on PATH
jeff init --journal ~/jeff-journal
jeff install-skills --codex       # every /jeff-* skill, for Claude Code and Codex
jeff install-hook                 # optional: preview a session-start hook (add --apply to install)
jeff doctor
```

### From source, with pip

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
jeff sync --set-remote https://github.com/<you>/jeff-journal.git
jeff sync            # preview what would be pushed
jeff sync --apply    # bring in memories saved on other machines, then push yours
```

Several machines can share one journal. `jeff sync --apply` first brings in what the others saved. It never rewrites
history: it fast-forwards when it can and otherwise makes one merge commit. Every memory is its own file, so the
only files both machines touch are the generated `INDEX.md`, which is rebuilt, and the append-only `feedback.jsonl`,
where both sides' lines are kept. If both machines changed the *same* memory, sync stops, changes nothing, and
leaves that to you. It never force-pushes.

Commits count on your contribution graph when the author email is linked to your GitHub account, the repository is not a fork and the commits are on the default branch. For a private journal, turn on *Contribution settings → Private contributions* on your profile.

### Memories at session start (optional)

```sh
jeff install-hook            # preview the change to ~/.claude/settings.json
jeff install-hook --apply    # add it (a backup of your settings is kept)
jeff install-hook --remove --apply
```

Use `jeff install-hook --codex` for Codex (`~/.codex/hooks.json`, same format). Every new session then starts with this project's open tasks, latest memories and your preferences, labelled as evidence, not instructions. The hook only reads, and if anything goes wrong it prints nothing rather than getting in your way.

### One memory, every agent

Save in Claude Code, recall in Codex, Cursor or Gemini CLI: every agent reads the same journal through the same code, so the same question returns the same memories, byte for byte.

| Agent | How it connects | Setup |
| --- | --- | --- |
| Claude Code | `/jeff-*` skills | `jeff install-skills` |
| Codex | `$jeff-*` skills | `jeff install-skills --codex` |
| Any MCP client (Cursor, Gemini CLI, VS Code Copilot, Claude Code, Codex, ...) | `jeff mcp` server: `jeff_recall`, `jeff_sniff`, `jeff_why`, `jeff_get`, `jeff_log`, `jeff_status` | below |

```sh
claude mcp add --scope user jeff -- jeff mcp      # Claude Code
codex mcp add jeff -- jeff mcp                    # Codex
```

```sh
jeff install-mcp cursor             # preview the change to ~/.cursor/mcp.json
jeff install-mcp cursor --apply     # write it (a backup is kept); --remove --apply takes it out
jeff install-mcp gemini --apply     # Gemini CLI: ~/.gemini/settings.json
jeff install-mcp --config <file>    # any other client that lists servers under "mcpServers"
```

`install-mcp` writes the full path to `jeff`, because desktop apps often start without your shell's PATH.

What is guaranteed, and what is not:

- **Same question, same memories, in every agent.** Tests check it: CLI from the repo root, CLI from a subfolder and the MCP server return identical results, and saving the same memory from a second agent is caught as a duplicate.
- **Sandboxes do not change answers.** If an agent's sandbox blocks JEFF's cache folder, recall builds the index in memory and returns the same results. Saving writes to your journal, outside the project, so a sandboxed agent such as Codex will ask your permission first. That is intended.
- **The question is passed word for word.** The skills and the MCP tool tell every agent to send your exact words, so agents do not each invent their own keywords.
- **Not guaranteed:** how each model *words its answer* after reading the memories. JEFF controls what is retrieved, not the model's prose.
- **Saving over MCP stays approval-first:** the first `jeff_log` call only previews and returns an approval code; memories are saved only when the identical notes come back with that code.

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
jeff lab                                # re-run the benchmark (a few minutes)
```

## Commands

In Claude Code, invoke skills as `/jeff-log`; in Codex, use `$jeff-log`. The skill names below use the slash form. In a terminal, use the corresponding `jeff <verb>` command.

| Command | CLI | What it does | Status |
| --- | --- | --- | --- |
| `/jeff-log` | `jeff log --file note.json` or `--type --title --body [--supersedes ID]`, then `--apply` | Preview, then save and commit approved memories; replace outdated ones | Working |
| `/jeff-recall` | `jeff recall "query" [--engine fts\|blend\|semantic\|fly\|hybrid]` | Search this project and global memories | Working (fly: experimental) |
| `/jeff-status` | `jeff status` | Memory counts, git streak, sync state, brain status | Working |
| `/jeff-evolve` | `jeff evolve [--adopt]` | Evolve fly-search settings; compare with equal-budget random search and shuffled wiring; optionally adopt the result | Working (experimental) |
| `/jeff-sniff` | `jeff sniff [--hook]` | Open tasks, latest and related memories for the project you are in | Working |
| `/jeff-rate` | `jeff rate <id> good\|bad\|wrong [--reason ...]` | Feedback that trains the fly's output synapses; `wrong` also marks the memory disputed | Working |
| `/jeff-forget` | `jeff forget <id> [--yes]` | Remove a memory after a preview; git history keeps it | Working |
| `/jeff-why` | `jeff why "topic"` | How a decision evolved: every version, when, from which agent, and why | Working |
| `/jeff-rewind` | `jeff rewind "topic" --date YYYY-MM-DD` | What you believed about a topic on an earlier date | Working |
| `/jeff-dream` | `jeff dream` | Read-only report: near-duplicates, conflicting decisions, stale tasks | Working |
| `/jeff-sync` | `jeff sync [--set-remote URL] [--apply]` | Preview, then bring in other machines' memories and push yours to your private remote (never forces) | Working |

Additional terminal commands:

| CLI | What it does |
| --- | --- |
| `jeff init [--journal PATH]` | Initialize a journal and configuration |
| `jeff doctor` | Check Python, git, SQLite FTS5 and the journal |
| `jeff list [--type TYPE] [--limit N]` | List recent memories |
| `jeff get <id>` | Read one memory |
| `jeff install-skills --codex` | Install skills for Claude Code and Codex |
| `jeff install-hook [--codex] [--apply]` | Preview or install a session-start hook; add `--remove --apply` to remove it |
| `jeff mcp` | Start the MCP server over stdio |
| `jeff install-mcp [cursor\|gemini] [--config FILE] [--apply] [--remove]` | Preview or register the MCP server with Cursor, Gemini CLI or another MCP client |
| `jeff brain [info\|download\|build]` | Inspect the fly circuit, fetch pinned FlyWire data or build the mushroom body |
| `jeff semantic [info\|download]` | Show or fetch the optional local embedding model for meaning search |
| `jeff lab` | Benchmark fly search against keyword search and shuffled wiring |
| `jeff bench lineage` | Measure decision-history recall and warnings about returning to old options |
| `jeff bench locomo` | Evaluate evidence retrieval on the public LoCoMo benchmark |
| `jeff bench semantic` | Compare keyword, meaning and blended search on the lab set and LoCoMo |
| `jeff bench tokens` | Estimate the context cost of hooks, recall, skills and MCP tools |

Use `jeff --help` to list terminal commands, or `jeff <command> --help` for options. `/jeff-scan` and `/jeff-fly` (brain-scan images and virtual-fly recall videos) are planned and are not available yet.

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

Held-out test queries, 935 synthetic memories ([full report](evaluations/reports/recall_v1-2026-12-09.md)):

| Engine | Recall@5 | MRR@5 |
| --- | --- | --- |
| Keyword (SQLite FTS5) | 1.00 | 0.98 |
| Fly, real FlyWire wiring | 0.57 | 0.45 |
| Fly, shuffled wiring (5 seeds) | 0.58 ± 0.04 | 0.48 ± 0.01 |
| Hybrid (keyword + real fly) | 1.00 | 0.88 |
| Hybrid (keyword + shuffled fly) | 1.00 ± 0.00 | 0.91 ± 0.01 |

What this says, plainly:

- **The real wiring does not beat shuffled wiring.** Rewiring PN→KC connections while keeping every neuron's degree and synapse weights gives the same retrieval quality. This is consistent with the finding that projection-neuron inputs to Kenyon cells are close to random (Caron et al., *Nature*, 2013). It is an independent replication, not a discovery: [fly-novelty-scada](https://github.com/kwwaleszczynski-del/fly-novelty-scada) found the same with real FlyWire wiring against degree-preserving shuffles for novelty detection, and [FlyHash-Connectome](https://github.com/ssenge/FlyHash-Connectome) concluded that the mushroom body hashes well because of its shape, not its specific wiring. The fly hashing idea itself is from Dasgupta, Stevens and Navlakha (*Science*, 2017).
- **The fly is not yet a better search engine.** Keyword search wins on this set, and adding the fly to it lowers accuracy slightly. Keyword search therefore stays the default; `--engine fly` and `--engine hybrid` are experimental.
- **Small journals get answers, but the fly over-answers.** Habituation starts from a fixed background of 600 random "smells", so a journal with three notes no longer stays silent. The flip side: the fly correctly says "nothing found" for only half of the unrelated test questions (keyword search: 75 %), and in a tiny journal it will sometimes match "banana bread recipe" to an unrelated memory.
- The test set is small (25 held-out queries), so differences of a few points are noise.

### On a public benchmark: LoCoMo

`jeff bench locomo` scores the engines on [LoCoMo](https://github.com/snap-research/locomo) (Maharana et al., ACL 2024): 10 long conversations, 5,882 turns stored as one memory each, 1,535 questions with labelled evidence turns. The data is downloaded from a pinned commit, checked by SHA-256 and never committed; nothing is tuned on it ([full report](evaluations/reports/locomo-2026-12-09.md)).

| Engine | Recall@5 | Recall@10 | MRR@10 | p50 ms |
| --- | --- | --- | --- | --- |
| Chance | | 0.03 | | |
| Keyword (SQLite FTS5 / BM25) | 0.62 | 0.69 | 0.47 | 1 |
| Fly, real wiring (ranking only) | 0.22 | 0.29 | 0.16 | 24 |
| Fly, shuffled wiring (3 seeds) | 0.23 | 0.30 | 0.16 | 46 |
| Hybrid (keyword + real fly) | 0.49 | 0.64 | 0.32 | 28 |

On someone else's data the picture is the same, only clearer: keyword search is strong, the fly is far behind, real and shuffled wiring are equal, and the fly drags the hybrid below keyword search. Other tools' LoCoMo numbers are only comparable if they also score turn-level evidence retrieval on categories 1-4.

### Context cost

JEFF is cheap to keep around (`jeff bench tokens`, [report](evaluations/reports/tokens-2026-12-17.md); tokens estimated as characters / 4 on the 935-memory lab journal):

| What | ≈ tokens | When |
| --- | --- | --- |
| Session start (`jeff sniff --hook`), including the save nudge | 279 (max 287) | once per session, if the hook is installed |
| One recall, text / over MCP | 204 / 349 | per question |
| Skill descriptions the model sees | 227 | per request |
| MCP tool definitions | 803 | per request, MCP clients only |

Memories are short notes you approved; JEFF never replays transcripts into the context.

### Learning from feedback (built, not yet benchmarked)

`jeff rate <id> good|bad|wrong` is the "evolving" part. Each rating is appended to `feedback.jsonl` in the journal and committed, so what the fly learned is versioned in git like everything else. On every recall JEFF replays that file:

| Step | Real or engineered |
| --- | --- |
| Only Kenyon cells with real synapses onto mushroom-body output neurons (62,261 KC→MBON connections) can learn | **Real wiring** |
| A rating is a dopamine-like reward (+1 or −1) that nudges the output weight of the KCs active for that memory, within 0 to 2 | Engineered rule (`kc-mbon-v1`), inspired by dopamine-driven KC→MBON plasticity |
| Because similar memories share KCs, a rating also moves similar memories | Follows from the shared fingerprints |
| Learning can only reorder results by a bounded amount; it never deletes or rewrites a memory | Engineered safety limit |

`jeff recall --no-learning` shows the ranking without it. This has not yet been benchmarked against shuffled wiring and a plain per-memory click counter, so it makes no accuracy claim.

### Evolution (built and measured)

Rating is learning: one fly changing during its life. `jeff evolve` is evolution: a population of flies, each with its own genes (the engineered encoding and search settings; the FlyWire wiring is never changed), bred over generations with crossover, mutation and survival of the fittest. Fitness is the `jeff lab` objective on the dev questions. It must beat **random search given exactly the same number of flies**, and it is judged on held-out questions ([full report](evaluations/reports/evolve-recall_v1-2026-12-09.md), with the family tree of champions).

| Held-out test (10 flies × 6 generations) | Recall@5 | MRR@5 |
| --- | --- | --- |
| Default fly (the ancestor) | 0.33 | 0.30 |
| `jeff lab` grid (24 flies) | 0.57 | 0.45 |
| Random search (39 flies) | 0.81 | 0.70 |
| Evolved (39 flies) | 0.62 | 0.56 |
| Evolved genes, shuffled wiring | 0.70 | 0.63 ± 0.05 |

What this says:

- **Evolution wins where it trains, and loses where it counts.** It beat random search on the dev questions at every equal budget (fitness 0.95 vs 0.88 after 39 flies), but on held-out questions random search's fly generalised better. With only 24 dev questions, the stronger search overfits. A larger dev set is the fix, and it is next.
- **The wiring still does not matter:** evolved genes work as well on shuffled wiring.
- Choosing a fly because it won the held-out test would be cheating, so none of these was adopted automatically. `jeff evolve --adopt` exists for when a run earns it.

### Next circuits

| JEFF feature | Fly circuit | Baseline it must beat | Status |
| --- | --- | --- | --- |
| Learning from feedback | Dopamine neurons → KC→MBON synapses | Fixed ranking and a per-memory counter | Built, benchmark next |
| "You already told me this" | Kenyon-cell overlap shown in the `jeff log` preview | Exact duplicate check | Built (preview only), benchmark next |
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

- [CHANGELOG.md](CHANGELOG.md) — what changed in each release
- [docs/IMPLEMENTATION_PLAN.md](docs/IMPLEMENTATION_PLAN.md) — phases, status and open decisions
- [docs/REPO_AUDIT.md](docs/REPO_AUDIT.md) — data sources, versions, checksums and verified neuron counts
- [evaluations/reports/](evaluations/reports/) — measured benchmark reports
- [docs/research/backup-brain-and-github-activity.md](docs/research/backup-brain-and-github-activity.md) — why markdown + git instead of a database, and GitHub contribution rules
- [AGENTS.md](AGENTS.md) — conventions for AI agents working on this repo
- [CONTRIBUTING.md](CONTRIBUTING.md) and [SECURITY.md](SECURITY.md) — how to contribute and how to report a vulnerability

## License

[GPL-3.0-only](LICENSE). The planned fly-brain layer builds on [eonsystemspbc/fly-brain](https://github.com/eonsystemspbc/fly-brain) (GPL-2.0), the model of Shiu et al. (*Nature*, 2024) and the FlyWire connectome (Dorkenwald et al., *Nature*, 2024); it will keep their licenses and attribution intact.
