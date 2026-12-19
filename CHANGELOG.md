# Changelog

All notable changes to JEFF. Measured results live in [evaluations/reports](evaluations/reports/).

## Unreleased

- `jeff sync --apply` brings in memories saved on other machines before pushing. It fast-forwards or makes one merge
  commit, never rewrites history, rebuilds `INDEX.md` and keeps both sides of `feedback.jsonl`. It stops without
  changing anything if two machines changed the same memory.
- `jeff install-mcp cursor|gemini` (or `--config FILE`) registers the MCP server, with a preview first, a backup and
  `--remove`.
- CONTRIBUTING.md, SECURITY.md and issue templates.

## 0.2.1 (2026-12-17)

- First release on PyPI as `jeff-memory`: `uv tool install jeff-memory` or `pipx install jeff-memory`. The command is
  still `jeff`.
- The synthetic evaluation case sets ship with the package, so `jeff lab` and `jeff bench` work from an install.
- Install hints now name the right package: `jeff-memory[semantic]`.

## 0.2.0 (2026-12-17)

### Decision lineage
- `--supersedes <id>` links a new decision to the one it replaces, in the same commit. `jeff why` traces the whole
  chain with dates, agents and reasons.
- Recall says "changed your mind" when a question is about an option you left. The save preview warns when a new
  memory goes back to one. Session start lists recent changes of mind.
- The save warning no longer fires on everyday words left over from an old decision. A draft that names an old option
  must also be about the same topic. On the fresh independent v5 set: 0 false alarms in 16 harmless drafts, 6 of 8
  returns caught.
- Agent-level check: with no memory, a coding agent went back to a replaced option in 14 of 14 questions; with JEFF's
  output, in 0 of 14.

### Search
- Optional local meaning search (`semantic` extra, `jeff semantic download`): bge-small-en-v1.5 INT8, pinned and
  checksummed, run on the CPU.
- `--engine semantic` and `--engine blend` (keyword + meaning). Blend is the default once the model is installed.
  LoCoMo recall@10: keyword 0.69, blend 0.76.
- The "changed your mind" checks use meaning too when the model is installed.

### Projects and agents
- Two git repos with the same folder name no longer share project memories. A repo is told apart by a private hash of
  its origin URL, or of its first commit, and the second one gets its own scope. Memories saved earlier keep their
  scope.
- One journal for every agent: MCP server (`jeff mcp`), Claude Code and Codex skills, and session-start hooks
  (`jeff install-hook`).
- Session start now ends with a nudge for the agent to offer `/jeff-log` when a decision is settled. Saving still
  needs a preview and your approval.
- New commands: `rate`, `forget`, `rewind`, `sniff`, `sync`, `dream`, `why`, `evolve`, `semantic`, `bench`.

### Fly brain (experimental)
- FlyWire v783 mushroom-body fingerprint search and `jeff lab`, checked against shuffled wiring. Real wiring has not
  beaten shuffled wiring on any benchmark.
- Learning from `jeff rate` and evolution with `jeff evolve`, compared with equal-budget random search.

### Engineering
- Tests run on every push: Ubuntu with Python 3.11 and 3.13, Windows with Python 3.12.
- Public benchmarks: LoCoMo, context cost, and decision lineage on independent held-out cases.

## 0.1.0 (2026-12-08)

- Git-native markdown journal, with one commit per approved memory.
- `jeff log`, `jeff recall` and `jeff status`, plus the matching agent skills.
- SQLite FTS5 recall, scoped to the project plus global memories.
- Secret guard and idempotent capture.
