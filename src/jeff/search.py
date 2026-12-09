"""Keyword search (SQLite FTS5) over the journal. The index is a disposable cache
rebuilt from the markdown files whenever they change; it never lives in git.

This is the baseline the fly-brain search will be measured against.
"""

from __future__ import annotations

import hashlib
import re
import sqlite3
from dataclasses import dataclass
from pathlib import Path

from .notes import Note

STOPWORDS = {
    "a", "an", "and", "are", "as", "at", "be", "by", "did", "do", "for", "from", "how", "i", "in", "is",
    "it", "my", "of", "on", "or", "the", "to", "was", "we", "what", "when", "where", "which", "who",
    "why", "with", "about", "should", "does", "you",
}

SCHEMA = """
CREATE TABLE IF NOT EXISTS meta(key TEXT PRIMARY KEY, value TEXT);
CREATE VIRTUAL TABLE IF NOT EXISTS mem USING fts5(
    id UNINDEXED, type UNINDEXED, scope UNINDEXED, status UNINDEXED, created UNINDEXED, path UNINDEXED,
    title, body, tags, tokenize='porter unicode61'
);
"""


@dataclass
class Hit:
    id: str
    type: str
    scope: str
    created: str
    path: str
    title: str
    snippet: str
    score: float


def _signature(notes: list[Note]) -> str:
    h = hashlib.sha256()
    for n in sorted(notes, key=lambda n: n.id):
        h.update(f"{n.id}|{n.hash}|{n.status}|{n.scope}|{','.join(n.tags)}\n".encode("utf-8"))
    return h.hexdigest()


def sync(db_path: Path, notes: list[Note], journal_root: Path) -> sqlite3.Connection:
    """Open (and refresh) the disposable index. If the cache cannot be written (a sandboxed agent, a read-only
    home), the index is built in memory instead: slower, but the same answers in every agent."""
    try:
        db_path.parent.mkdir(parents=True, exist_ok=True)
        return _sync(sqlite3.connect(db_path), notes, journal_root)
    except (OSError, sqlite3.Error):
        return _sync(sqlite3.connect(":memory:"), notes, journal_root)


def _sync(con: sqlite3.Connection, notes: list[Note], journal_root: Path) -> sqlite3.Connection:
    con.executescript(SCHEMA)
    sig = _signature(notes)
    row = con.execute("SELECT value FROM meta WHERE key='signature'").fetchone()
    if not row or row[0] != sig:
        with con:
            con.execute("DELETE FROM mem")
            con.executemany(
                "INSERT INTO mem(id,type,scope,status,created,path,title,body,tags) VALUES (?,?,?,?,?,?,?,?,?)",
                [
                    (n.id, n.type, n.scope, n.status, n.created,
                     n.path.relative_to(journal_root).as_posix() if n.path else "",
                     n.title, n.body, " ".join(n.tags))
                    for n in notes
                ],
            )
            con.execute("INSERT OR REPLACE INTO meta(key,value) VALUES ('signature',?)", (sig,))
    return con


FLY_SCHEMA = """
CREATE TABLE IF NOT EXISTS fly_fp(id TEXT, circuit TEXT, hash TEXT, fp BLOB, PRIMARY KEY(id, circuit));
"""


def fly_search(con: sqlite3.Connection, circuit, params, notes: list[Note], journal_root: Path,
               query: str, scopes: list[str] | None, limit: int = 5, memo: dict | None = None) -> list[Hit]:
    """Rank notes by mushroom-body fingerprint overlap. Fingerprints are cached per (note, circuit, params)
    in SQLite; `memo` additionally keeps them in memory across many queries (benchmarks)."""
    from .brain import mushroom as mb

    q = circuit.fingerprint(query, params, fraction=params.query_active)
    if not q:
        return []
    tag = f"{circuit.label}|{params.tag()}"
    if memo is not None and tag in memo:
        fps, familiarity, seen = memo[tag]
    else:
        fps = _note_fingerprints(con, circuit, params, notes, tag)
        # Familiarity = what the fly met before your journal (background) + your journal itself.
        familiarity, seen = circuit.background(params)
        familiarity = dict(familiarity)
        for k, c in mb.kc_familiarity(fps.values()).items():
            familiarity[k] = familiarity.get(k, 0) + c
        seen += len(fps)
        if memo is not None:
            memo[tag] = (fps, familiarity, seen)
    weights = mb.habituation_weights(familiarity, seen, q)
    total = sum(weights.values())
    hits: list[Hit] = []
    for n in notes:
        if n.id not in fps or (scopes is not None and n.scope not in scopes):
            continue
        s = mb.weighted_score(q, fps[n.id], weights, total)
        if s >= params.threshold:
            rel = n.path.relative_to(journal_root).as_posix() if n.path else ""
            snippet = n.body if len(n.body) <= 160 else n.body[:157] + "…"
            hits.append(Hit(n.id, n.type, n.scope, n.created, rel, n.title, snippet, round(s, 4)))
    hits.sort(key=lambda h: (-h.score, h.id))
    return hits[: max(1, min(limit, 50))]


def note_fingerprints(con: sqlite3.Connection, circuit, params, notes: list[Note]) -> dict[str, frozenset[int]]:
    return _note_fingerprints(con, circuit, params, notes, f"{circuit.label}|{params.tag()}")


def _note_fingerprints(con: sqlite3.Connection, circuit, params, notes: list[Note], tag: str) -> dict[str, frozenset[int]]:
    from .brain import mushroom as mb

    try:
        con.executescript(FLY_SCHEMA)
    except sqlite3.Error:
        pass
    try:
        cached = {row[0]: (row[1], row[2]) for row in
                  con.execute("SELECT id, hash, fp FROM fly_fp WHERE circuit=?", (tag,))}
    except sqlite3.Error:
        cached = {}
    fps: dict[str, frozenset[int]] = {}
    fresh: list[tuple[str, str, str, bytes]] = []
    for n in notes:
        if n.status != "active":
            continue
        c = cached.get(n.id)
        if c and c[0] == n.hash:
            fps[n.id] = mb.unpack(c[1])
        else:
            fps[n.id] = circuit.fingerprint(f"{n.body} {' '.join(n.tags)}", params, title=n.title)
            fresh.append((n.id, tag, n.hash, mb.pack(fps[n.id])))
    if fresh:
        try:
            with con:
                con.executemany("INSERT OR REPLACE INTO fly_fp(id,circuit,hash,fp) VALUES (?,?,?,?)", fresh)
        except sqlite3.Error:
            pass  # cache only; the fingerprints are already computed
    return fps


def fuse(*rankings: list[Hit], limit: int = 5, k: int = 60) -> list[Hit]:
    """Reciprocal rank fusion: a standard, parameter-light way to combine rankings."""
    scores: dict[str, float] = {}
    first: dict[str, Hit] = {}
    for ranking in rankings:
        for rank, h in enumerate(ranking):
            scores[h.id] = scores.get(h.id, 0.0) + 1.0 / (k + rank + 1)
            first.setdefault(h.id, h)
    order = sorted(scores, key=lambda i: (-scores[i], i))[:limit]
    return [Hit(**{**first[i].__dict__, "score": round(scores[i], 5)}) for i in order]


def build_query(text: str) -> str | None:
    tokens = [t for t in re.findall(r"\w+", text.lower()) if t not in STOPWORDS and len(t) > 1]
    if not tokens:
        return None
    return " OR ".join(f'"{t}"*' for t in dict.fromkeys(tokens))


def search(con: sqlite3.Connection, query: str, scopes: list[str] | None, limit: int = 5,
           statuses: tuple[str, ...] = ("active",)) -> list[Hit]:
    fts = build_query(query)
    if fts is None:
        return []
    sql = (
        "SELECT id,type,scope,created,path,title,"
        " snippet(mem, 7, '[', ']', '…', 14),"
        " bm25(mem, 0,0,0,0,0,0, 3.0, 1.0, 2.0) AS score"
        f" FROM mem WHERE mem MATCH ? AND status IN ({','.join('?' * len(statuses))})"
    )
    params: list[object] = [fts, *statuses]
    if scopes is not None:
        sql += f" AND scope IN ({','.join('?' * len(scopes))})"
        params += scopes
    sql += " ORDER BY score LIMIT ?"
    params.append(max(1, min(limit, 50)))
    return [Hit(*row) for row in con.execute(sql, params).fetchall()]
