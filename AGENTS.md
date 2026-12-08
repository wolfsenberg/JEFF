# Working on JEFF

- Python package in `src/jeff`, standard library only. Run `python -m pytest -q` before every commit; tests use synthetic data and temporary journals only.
- Every command is a `/jeff-<verb>` skill backed by a `jeff <verb>` CLI subcommand. Skills live in `src/jeff/skills/` and are installed with `jeff install-skills --codex`.
- The journal (markdown + git) is the only source of truth. Search indexes are disposable caches outside git.
- Fly-brain features must say whether a result is measured in the model or only inspired by it, must be benchmarked against a plain baseline and shuffled wiring, and must never delete or rewrite memories.
- Never push, add remotes or download large data without the owner's explicit approval. Never commit memory databases, journals, `.parquet` data or secrets.
- Commit messages: `type/short description`, for example `feat/add mushroom-body fingerprint search` or `docs/update implementation plan`.
- Plan and status: `docs/IMPLEMENTATION_PLAN.md`. Upstream audit: `docs/REPO_AUDIT.md`.
