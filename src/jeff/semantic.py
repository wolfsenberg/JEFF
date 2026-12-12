"""Meaning-based search: a small local embedding model (optional `semantic` extra).

Model: BAAI/bge-small-en-v1.5, INT8 ONNX export by Qdrant (MIT), 384-dim, CLS pooling, run with onnxruntime on
the CPU. Downloaded once by `jeff semantic download` from a pinned Hugging Face commit, checked by SHA-256 and kept
outside git. Embeddings are cached in the disposable index, keyed by memory hash, so a memory is embedded once.
Nothing is sent anywhere: the model runs locally.
"""

from __future__ import annotations

import hashlib
import os
import sqlite3
import urllib.request
from dataclasses import dataclass
from pathlib import Path

from .notes import Note
from .search import Hit

MODEL = {
    "name": "bge-small-en-v1.5-int8",
    "repo": "Qdrant/bge-small-en-v1.5-onnx-Q",
    "commit": "aa8f8b060edb00e03bfdd08813a2949946c8ba55",
    "license": "MIT",
    "cite": "Xiao et al., C-Pack: Packaged Resources To Advance General Chinese Embedding (BGE), 2023",
    "files": {
        "model_optimized.onnx": ("51f1bd0addd6e859e42c2c8021a5e5461385bb676a649f4b269aa445449f2431", 66465124),
        "tokenizer.json": ("d241a60d5e8f04cc1b2b3e9ef7a4921b27bf526d9f6050ab90f9267a1f9e5c66", 711396),
    },
}
QUERY_PREFIX = "Represent this sentence for searching relevant passages: "  # recommended for bge v1.5 queries
MAX_TOKENS = 256
BATCH = 32
DEFAULT_THRESHOLD = 0.0
# Below this cosine similarity recall says "nothing found". Chosen on the dev split of the lab set only
# (`jeff bench semantic`), then frozen; see evaluations/reports/semantic-*.md.
THRESHOLDS = {"semantic": 0.6, "blend": 0.7}


def model_dir(home: Path) -> Path:
    """JEFF_MODEL_HOME lets several JEFF homes (benchmarks, tests) share one downloaded model."""
    base = Path(os.environ["JEFF_MODEL_HOME"]) if os.environ.get("JEFF_MODEL_HOME") else home
    return base / "models" / MODEL["name"]


def _sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def installed(home: Path) -> bool:
    d = model_dir(home)
    return all((d / name).exists() and (d / name).stat().st_size == size for name, (_, size) in MODEL["files"].items())


def verify(home: Path) -> dict[str, bool]:
    d = model_dir(home)
    return {name: (d / name).exists() and _sha256(d / name) == sha for name, (sha, _) in MODEL["files"].items()}


def download(home: Path, log=print) -> Path:
    d = model_dir(home)
    d.mkdir(parents=True, exist_ok=True)
    for name, (sha, size) in MODEL["files"].items():
        dest = d / name
        if dest.exists() and _sha256(dest) == sha:
            continue
        url = f"https://huggingface.co/{MODEL['repo']}/resolve/{MODEL['commit']}/{name}"
        log(f"  downloading {name} ({size / 1e6:.1f} MB) from {MODEL['repo']} @ {MODEL['commit'][:7]}…")
        tmp = dest.with_suffix(dest.suffix + ".part")
        with urllib.request.urlopen(url, timeout=120) as r, tmp.open("wb") as f:  # noqa: S310 - fixed https URL
            while chunk := r.read(1 << 16):
                f.write(chunk)
        if _sha256(tmp) != sha:
            tmp.unlink(missing_ok=True)
            raise ValueError(f"{name}: checksum mismatch; file discarded")
        tmp.replace(dest)
    return d


def available() -> bool:
    try:
        import numpy  # noqa: F401
        import onnxruntime  # noqa: F401
        import tokenizers  # noqa: F401
    except ImportError:
        return False
    return True


class Encoder:
    """Text -> unit vectors. `label` identifies the model in caches."""

    label = MODEL["name"]

    def __init__(self, home: Path):
        import numpy as np
        import onnxruntime as ort
        from tokenizers import Tokenizer

        self.np = np
        self._ort = ort
        self._path = str(model_dir(home) / "model_optimized.onnx")
        self._sessions: dict[int, object] = {}
        self.inputs = {i.name for i in self._session(1).get_inputs()}
        self.tok = Tokenizer.from_file(str(model_dir(home) / "tokenizer.json"))
        self.tok.enable_truncation(MAX_TOKENS)
        self.tok.enable_padding()

    def _session(self, threads: int):
        """One thread for single texts, a few for batches. Measured on a busy 16-thread laptop: a query took
        18 ms on 1 thread but 60-350 ms on 4-16, because every operation waits for its slowest thread. Spinning
        threads are off so two JEFF processes (an MCP server and a hook, say) do not starve each other."""
        if threads not in self._sessions:
            opts = self._ort.SessionOptions()
            opts.log_severity_level = 3
            opts.intra_op_num_threads = threads
            opts.inter_op_num_threads = 1
            opts.add_session_config_entry("session.intra_op.allow_spinning", "0")
            self._sessions[threads] = self._ort.InferenceSession(self._path, opts, providers=["CPUExecutionProvider"])
        return self._sessions[threads]

    def encode(self, texts: list[str], query: bool = False):
        np = self.np
        if not texts:
            return np.zeros((0, 384), dtype=np.float32)
        session = self._session(1 if len(texts) == 1 else min(4, os.cpu_count() or 1))
        order = sorted(range(len(texts)), key=lambda i: len(texts[i]))  # similar lengths: less padding
        out = np.zeros((len(texts), 384), dtype=np.float32)
        for start in range(0, len(texts), BATCH):
            idx = order[start: start + BATCH]
            enc = self.tok.encode_batch([QUERY_PREFIX + texts[i] if query else texts[i] for i in idx])
            ids = np.array([e.ids for e in enc], dtype=np.int64)
            mask = np.array([e.attention_mask for e in enc], dtype=np.int64)
            feed = {"input_ids": ids, "attention_mask": mask}
            if "token_type_ids" in self.inputs:
                feed["token_type_ids"] = np.zeros_like(ids)
            cls = session.run(None, feed)[0][:, 0]
            out[idx] = cls / np.linalg.norm(cls, axis=1, keepdims=True)
        return out


SEM_SCHEMA = "CREATE TABLE IF NOT EXISTS sem_vec(id TEXT, model TEXT, hash TEXT, vec BLOB, PRIMARY KEY(id, model));"


def note_text(n: Note) -> str:
    return f"{n.title}. {n.body}" + (f" ({', '.join(n.tags)})" if n.tags else "")


def vectors(con: sqlite3.Connection, enc, notes: list[Note], memo: dict | None = None):
    """Unit vectors for these notes, from the cache when the memory is unchanged."""
    np = enc.np
    key = (enc.label, tuple(n.id for n in notes), tuple(n.hash for n in notes))
    if memo is not None and key in memo:
        return memo[key]
    try:
        con.executescript(SEM_SCHEMA)
        cached = {r[0]: (r[1], r[2]) for r in con.execute("SELECT id, hash, vec FROM sem_vec WHERE model=?", (enc.label,))}
    except sqlite3.Error:
        cached = {}
    vecs = [None] * len(notes)
    todo = []
    for i, n in enumerate(notes):
        c = cached.get(n.id)
        if c and c[0] == n.hash:
            vecs[i] = np.frombuffer(c[1], dtype=np.float32)
        else:
            todo.append(i)
    if todo:
        fresh = enc.encode([note_text(notes[i]) for i in todo]).astype(np.float32)
        for i, v in zip(todo, fresh):
            vecs[i] = v
        try:
            with con:
                con.executemany("INSERT OR REPLACE INTO sem_vec(id, model, hash, vec) VALUES (?,?,?,?)",
                                [(notes[i].id, enc.label, notes[i].hash, v.tobytes()) for i, v in zip(todo, fresh)])
        except sqlite3.Error:
            pass  # cache only
    mat = np.vstack(vecs) if vecs else np.zeros((0, 384), dtype=np.float32)
    if memo is not None:
        memo[key] = mat
    return mat


@dataclass
class SemanticParams:
    threshold: float = DEFAULT_THRESHOLD


def semantic_search(con: sqlite3.Connection, enc, notes: list[Note], journal_root: Path, query: str,
                    scopes: list[str] | None, limit: int = 5, threshold: float = DEFAULT_THRESHOLD,
                    statuses: tuple[str, ...] = ("active",), memo: dict | None = None) -> list[Hit]:
    pool = [n for n in notes if n.status in statuses and (scopes is None or n.scope in scopes)]
    if not pool or not query.strip():
        return []
    mat = vectors(con, enc, pool, memo)
    q = enc.encode([query], query=True)[0]
    sims = mat @ q
    order = sims.argsort()[::-1][: max(1, min(limit, 50))]
    hits = []
    for i in order:
        s = float(sims[i])
        if s < threshold:
            break
        n = pool[i]
        rel = n.path.relative_to(journal_root).as_posix() if n.path else ""
        snippet = n.body if len(n.body) <= 160 else n.body[:157] + "…"
        hits.append(Hit(n.id, n.type, n.scope, n.created, rel, n.title, snippet, round(s, 4)))
    return hits


_LOADED: dict[str, "Encoder"] = {}


def load(home: Path):
    """The encoder, or None when the extra or the model is missing. Loaded once per process."""
    if not available() or not installed(home):
        return None
    key = str(model_dir(home))
    if key not in _LOADED:
        _LOADED[key] = Encoder(home)
    return _LOADED[key]


def cache_connection(db: Path) -> sqlite3.Connection:
    """The embedding cache in the disposable index, or an in-memory one if that is not writable."""
    try:
        db.parent.mkdir(parents=True, exist_ok=True)
        con = sqlite3.connect(db)
        con.executescript(SEM_SCHEMA)
        return con
    except (OSError, sqlite3.Error):
        return sqlite3.connect(":memory:")


def for_lineage(home: Path):
    """The encoder for the "changed your mind" checks, used automatically when set up. Never raises: these checks
    only add warnings, so a broken model must not stop a save or a search. JEFF_NO_SEMANTIC=1 turns it off."""
    if os.environ.get("JEFF_NO_SEMANTIC"):
        return None
    try:
        return load(home)
    except Exception:  # noqa: BLE001
        return None
