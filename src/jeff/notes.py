"""A memory is one markdown file with a small, strict frontmatter block."""

from __future__ import annotations

import hashlib
import re
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path

TYPES = ("prompt", "decision", "preference", "lesson", "fact", "task")
STATUSES = ("active", "superseded", "disputed", "archived")
TAG_RE = re.compile(r"^[a-z0-9][a-z0-9-]{0,39}$")


@dataclass
class Note:
    id: str
    type: str
    title: str
    body: str
    scope: str
    tags: list[str] = field(default_factory=list)
    source: str = "cli"
    created: str = ""
    status: str = "active"
    hash: str = ""
    path: Path | None = None
    supersedes: str = ""  # id of the memory this one replaced (decision lineage)
    repo: str = ""  # private id of the git repo a project memory came from (tells same-named repos apart)


class NoteParseError(ValueError):
    pass


def utcnow() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def normalize(text: str) -> str:
    return re.sub(r"\s+", " ", text.strip().lower())


def content_hash(title: str, body: str) -> str:
    return hashlib.sha256(f"{normalize(title)}\n{normalize(body)}".encode("utf-8")).hexdigest()[:16]


def slugify(text: str, max_len: int = 48) -> str:
    s = re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")
    return s[:max_len].rstrip("-") or "note"


def make_id(created: str, title: str, h: str) -> str:
    return f"{created[:10].replace('-', '')}-{slugify(title)}-{h[:4]}"


def rel_path(note: Note) -> Path:
    return Path("notes") / note.created[:4] / note.created[5:7] / f"{note.id}.md"


def render(note: Note) -> str:
    lines = [
        "---",
        f"id: {note.id}",
        f"type: {note.type}",
        f"title: {note.title}",
        f"scope: {note.scope}",
        f"tags: [{', '.join(note.tags)}]",
        f"source: {note.source}",
        f"created: {note.created}",
        f"status: {note.status}",
        f"hash: {note.hash}",
        *([f"supersedes: {note.supersedes}"] if note.supersedes else []),
        *([f"repo: {note.repo}"] if note.repo else []),
        "---",
        "",
        f"# {note.title}",
        "",
        note.body.strip(),
        "",
    ]
    return "\n".join(lines)


def parse(text: str, path: Path | None = None) -> Note:
    lines = text.replace("\r\n", "\n").split("\n")
    if not lines or lines[0].strip() != "---":
        raise NoteParseError("missing frontmatter")
    try:
        end = lines.index("---", 1)
    except ValueError as e:
        raise NoteParseError("unterminated frontmatter") from e
    meta: dict[str, str] = {}
    for line in lines[1:end]:
        key, sep, value = line.partition(":")
        if sep:
            meta[key.strip()] = value.strip()
    for required in ("id", "type", "title"):
        if not meta.get(required):
            raise NoteParseError(f"frontmatter missing '{required}'")
    title = meta["title"]
    body = "\n".join(lines[end + 1 :]).strip()
    if body.startswith(f"# {title}"):
        body = body[len(title) + 2 :].strip()
    raw_tags = meta.get("tags", "").strip().strip("[]")
    tags = [t.strip() for t in raw_tags.split(",") if t.strip()]
    return Note(
        id=meta["id"],
        type=meta["type"],
        title=title,
        body=body,
        scope=meta.get("scope", "global"),
        tags=tags,
        source=meta.get("source", "unknown"),
        created=meta.get("created", ""),
        status=meta.get("status", "active"),
        hash=meta.get("hash") or content_hash(title, body),
        path=path,
        supersedes=meta.get("supersedes", ""),
        repo=meta.get("repo", ""),
    )
