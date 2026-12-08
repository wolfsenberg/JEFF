"""Git with fixed argument lists only. No shell, no push, no remote changes."""

from __future__ import annotations

import shutil
import subprocess
from pathlib import Path


class GitError(RuntimeError):
    pass


def available() -> bool:
    return shutil.which("git") is not None


def run(repo: Path, *args: str) -> str:
    proc = subprocess.run(
        ["git", "-C", str(repo), *args],
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
    )
    if proc.returncode != 0:
        detail = (proc.stderr or proc.stdout).strip().splitlines()
        raise GitError(detail[-1] if detail else f"git {args[0]} failed")
    return proc.stdout


def toplevel(path: Path) -> Path | None:
    try:
        return Path(run(path, "rev-parse", "--show-toplevel").strip()).resolve()
    except (GitError, FileNotFoundError, NotADirectoryError):
        return None


def is_repo(path: Path) -> bool:
    return path.is_dir() and toplevel(path) == path.resolve()


def init(path: Path) -> None:
    run(path, "init", "-q", "-b", "main")


def commit_paths(repo: Path, paths: list[str], message: str) -> str | None:
    """Stage and commit exactly these paths. Returns the new SHA, or None if nothing changed."""
    run(repo, "add", "--", *paths)
    staged = run(repo, "diff", "--cached", "--name-only", "--", *paths).strip()
    if not staged:
        return None
    run(repo, "commit", "-q", "-m", message, "--", *paths)
    return run(repo, "rev-parse", "HEAD").strip()


def commit_days(repo: Path) -> list[str]:
    try:
        out = run(repo, "log", "--format=%ad", "--date=short")
    except GitError:
        return []
    return [line for line in out.splitlines() if line]


def remotes(repo: Path) -> list[str]:
    try:
        return run(repo, "remote").split()
    except GitError:
        return []


def unpushed(repo: Path) -> int | None:
    try:
        return int(run(repo, "rev-list", "--count", "@{u}..HEAD").strip())
    except (GitError, ValueError):
        return None


def dirty_files(repo: Path) -> list[str]:
    try:
        return [line[3:] for line in run(repo, "status", "--porcelain").splitlines() if line]
    except GitError:
        return []
