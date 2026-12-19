# Contributing to JEFF

Thanks for helping. A few rules keep JEFF trustworthy:

- **Standard library only in the core.** Optional extras (`brain`, `semantic`) may add dependencies; the core may not.
- **Tests use synthetic data and temporary journals only.** Run `python -m pytest -q` before every commit. CI runs the
  same tests on Linux and Windows.
- **The journal is the only source of truth.** Search indexes and embeddings are disposable caches outside git. Nothing
  may delete or rewrite a memory without a preview and the owner's approval.
- **Measure claims honestly.** A change to search or to the "changed your mind" checks needs a number:
  - Compare against the plain baseline (keyword search; for fly-brain work, also shuffled wiring).
  - Tune only on development cases. Report held-out cases once, after the design is frozen.
  - Keep results that look bad. Reports go in `evaluations/reports/`.
- **Never commit** memory databases, journals, `.parquet` data, downloaded benchmark data or secrets.
- **Commit messages:** `type/short description`, for example `feat/add jeff why` or `fix/quiet the save guard`.
- **Commands:** every command is a `/jeff-<verb>` skill backed by a `jeff <verb>` CLI subcommand. Skills live in
  `src/jeff/skills/`.

## Development setup

```sh
git clone https://github.com/wolfsenberg/JEFF.git
cd JEFF
uv tool install --editable ".[dev]"     # or: pip install -e ".[dev]"
python -m pytest -q
```

See [docs/IMPLEMENTATION_PLAN.md](docs/IMPLEMENTATION_PLAN.md) for what is planned and
[AGENTS.md](AGENTS.md) for conventions that AI agents working on this repo follow.
