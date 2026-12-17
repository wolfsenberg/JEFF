"""Where JEFF keeps things.

- JEFF_HOME (runtime, never in git): config.toml, search index cache, idempotency state.
- Journal (the memory itself): a git repo of markdown notes. Default ~/jeff-journal.
"""

from __future__ import annotations

import json
import os
import tomllib
from dataclasses import dataclass
from pathlib import Path


def jeff_home() -> Path:
    env = os.environ.get("JEFF_HOME")
    if env:
        return Path(env).expanduser().resolve()
    if os.name == "nt":
        base = os.environ.get("LOCALAPPDATA") or str(Path.home() / "AppData" / "Local")
        return Path(base) / "jeff"
    base = os.environ.get("XDG_DATA_HOME") or str(Path.home() / ".local" / "share")
    return Path(base) / "jeff"


DEFAULT_JOURNAL = Path.home() / "jeff-journal"


@dataclass(frozen=True)
class Config:
    home: Path
    journal: Path

    @property
    def config_file(self) -> Path:
        return self.home / "config.toml"

    @property
    def index_db(self) -> Path:
        return self.home / "cache" / "index.sqlite3"

    @property
    def events_file(self) -> Path:
        return self.home / "state" / "events.json"

    @property
    def brain_dir(self) -> Path:
        return self.home / "brain"

    @property
    def circuit_file(self) -> Path:
        return self.brain_dir / "mushroom_body_v783.json.gz"

    @property
    def params_file(self) -> Path:
        return self.brain_dir / "params.json"


def load() -> Config:
    home = jeff_home()
    journal: Path | None = None
    env = os.environ.get("JEFF_JOURNAL")
    if env:
        journal = Path(env)
    else:
        f = home / "config.toml"
        if f.exists():
            data = tomllib.loads(f.read_text(encoding="utf-8"))
            path = data.get("journal", {}).get("path")
            if isinstance(path, str) and path:
                journal = Path(path)
    return Config(home=home, journal=(journal or DEFAULT_JOURNAL).expanduser().resolve())


def save(cfg: Config) -> None:
    cfg.home.mkdir(parents=True, exist_ok=True)
    # json.dumps yields a valid TOML basic string for a plain path.
    text = "[journal]\npath = " + json.dumps(cfg.journal.as_posix()) + "\n"
    cfg.config_file.write_text(text, encoding="utf-8", newline="\n")


def case_file(name: str) -> Path:
    """A bundled evaluation case set: from the repo checkout when there is one, else from the installed package."""
    here = Path(__file__).resolve().parent
    repo = here.parents[1] / "evaluations" / "cases" / name
    return repo if repo.exists() else here / "cases" / name
