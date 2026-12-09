"""Mushroom-body fingerprint search.

Pipeline for a piece of text:
1. "Smell": words and character trigrams are hashed onto projection neurons (PNs). Engineered encoding.
2. Kenyon-cell drive: each KC sums its PN inputs weighted by the REAL FlyWire synapse counts,
   divided by the KC's total PN input (so heavily wired KCs do not win every time). Real wiring, engineered rule.
3. APL-style inhibition: only the most driven KCs stay active (top fraction). Engineered k-winners-take-all,
   inspired by the APL neuron's global feedback inhibition.
The active KC set is the fingerprint. Search = overlap between the query's and each note's fingerprints.

A `shuffled` circuit keeps every PN's out-degree and every KC's in-degree but rewires who connects to whom.
It is the control that tells us whether the real wiring matters.
"""

from __future__ import annotations

import gzip
import hashlib
import heapq
import json
import math
import random
import re
from array import array
from dataclasses import dataclass
from pathlib import Path

STOP = {
    "a", "an", "and", "are", "as", "at", "be", "by", "did", "do", "for", "from", "how", "i", "in", "is", "it",
    "its", "my", "of", "on", "or", "the", "to", "was", "we", "what", "when", "where", "which", "who", "why",
    "with", "about", "should", "does", "you", "this", "that", "our", "us", "use", "used", "using", "can", "will",
    "not", "no", "so", "if", "than", "then", "there", "they", "them", "be", "been", "have", "has", "had", "me",
}
SUFFIXES = ("ations", "ation", "ings", "ing", "edly", "ed", "ies", "es", "s", "ly")
BACKGROUND_SIZE = 600


@dataclass(frozen=True)
class Params:
    pn_per_feature: int = 3
    trigram_weight: float = 0.5
    title_weight: float = 2.0
    note_active: float = 0.10  # fraction of KCs kept active for a stored note
    query_active: float = 0.05  # fraction of KCs kept active for a query
    threshold: float = 0.30  # minimum overlap score to count as a match

    def tag(self) -> str:
        # Identifies a stored-note fingerprint; query-only settings are deliberately not part of it.
        return f"p{self.pn_per_feature}-t{self.trigram_weight}-w{self.title_weight}-n{self.note_active}"


def stem(word: str) -> str:
    for suf in SUFFIXES:
        if word.endswith(suf) and len(word) - len(suf) >= 3:
            return word[: -len(suf)]
    return word


def features(text: str, weight: float, p: Params) -> dict[str, float]:
    counts: dict[str, int] = {}
    for w in re.findall(r"[a-z0-9]+", text.lower()):
        if w in STOP or len(w) < 2:
            continue
        s = stem(w)
        counts[s] = counts.get(s, 0) + 1
    out: dict[str, float] = {}
    for s, n in counts.items():
        tf = weight * (1.0 + math.log(n))
        out["w:" + s] = out.get("w:" + s, 0.0) + tf
        padded = f"#{s}#"
        grams = [padded[i : i + 3] for i in range(len(padded) - 2)]
        for g in grams:
            out["g:" + g] = out.get("g:" + g, 0.0) + tf * p.trigram_weight / len(grams)
    return out


class Circuit:
    def __init__(self, n_pn: int, n_kc: int, edges: list[tuple[int, int, int]], label: str, info: dict | None = None):
        self.n_pn, self.n_kc, self.label, self.info = n_pn, n_kc, label, info or {}
        self.out: list[list[tuple[int, float]]] = [[] for _ in range(n_pn)]
        kc_in = [0.0] * n_kc
        for p, k, w in edges:
            kc_in[k] += w
        for p, k, w in edges:
            self.out[p].append((k, w / kc_in[k]))
        self.active_kcs = sum(1 for x in kc_in if x > 0)
        self.edges = edges
        self.cache_dir: Path | None = None
        self._background: dict[str, tuple[dict[int, int], int]] = {}

    @classmethod
    def load(cls, path: Path) -> "Circuit":
        with gzip.open(path, "rt", encoding="utf-8") as f:
            data = json.load(f)
        if data.get("format") != "jeff-mushroom-body/1":
            raise ValueError("unknown circuit format")
        edges = [(int(p), int(k), int(w)) for p, k, w in data["pn_kc"]]
        h = hashlib.sha256(json.dumps(data["pn_kc"]).encode()).hexdigest()[:12]
        c = cls(len(data["pn"]), len(data["kc"]), edges, f"flywire783-{h}",
                {"counts": data["counts"], "sources": data["sources"], "kc_mbon": data.get("kc_mbon", [])})
        c.cache_dir = path.parent
        return c

    def background(self, p: Params, n: int = BACKGROUND_SIZE, seed: int = 0) -> tuple[dict[int, int], int]:
        """How often each KC fires for random "smells" the fly has met before your journal existed.

        Random tokens are hashed onto PNs, so this measures which KCs the wiring itself makes loud.
        Engineered prior for habituation; cached in memory and next to the circuit file.
        """
        key = f"{p.tag()}-n{n}-s{seed}"
        if key in self._background:
            return self._background[key]
        f = self.cache_dir / f"background-{self.label}-{key}.json" if self.cache_dir else None
        if f and f.exists():
            raw = json.loads(f.read_text(encoding="utf-8"))
            result = ({int(k): v for k, v in raw["counts"].items()}, raw["n"])
        else:
            rng = random.Random(seed)
            counts: dict[int, int] = {}
            for _ in range(n):
                words = " ".join("".join(rng.choice("abcdefghijklmnopqrstuvwxyz") for _ in range(rng.randint(4, 9)))
                                 for _ in range(rng.randint(6, 20)))
                for k in self.fingerprint(words, p):
                    counts[k] = counts.get(k, 0) + 1
            result = (counts, n)
            if f:
                try:
                    f.write_text(json.dumps({"n": n, "counts": counts}), encoding="utf-8")
                except OSError:
                    pass  # cache only
        self._background[key] = result
        return result

    def shuffled(self, seed: int) -> "Circuit":
        """Degree-preserving control: same PN out-degrees, KC in-degrees and weights; random pairing."""
        rng = random.Random(seed)
        kcs = [k for _, k, _ in self.edges]
        rng.shuffle(kcs)
        edges = [(p, k, w) for (p, _, w), k in zip(self.edges, kcs)]
        return Circuit(self.n_pn, self.n_kc, edges, f"{self.label}-shuffled{seed}", self.info)

    # ---- the fly ----
    def pn_activity(self, feats: dict[str, float], p: Params) -> dict[int, float]:
        act: dict[int, float] = {}
        for f, w in feats.items():
            d = hashlib.blake2b(f.encode("utf-8"), digest_size=16).digest()
            seen = set()
            for i in range(p.pn_per_feature):
                pn = int.from_bytes(d[i * 4 : i * 4 + 4], "little") % self.n_pn
                if pn in seen:
                    continue
                seen.add(pn)
                act[pn] = act.get(pn, 0.0) + w
        return act

    def fingerprint(self, text: str, p: Params, title: str = "", fraction: float | None = None) -> frozenset[int]:
        feats = features(text, 1.0, p)
        for k, v in features(title, p.title_weight, p).items():
            feats[k] = feats.get(k, 0.0) + v
        drive: dict[int, float] = {}
        for pn, a in self.pn_activity(feats, p).items():
            for kc, w in self.out[pn]:
                drive[kc] = drive.get(kc, 0.0) + a * w
        k = max(1, round((fraction if fraction is not None else p.note_active) * self.active_kcs))
        return frozenset(i for i, _ in heapq.nlargest(k, drive.items(), key=lambda kv: (kv[1], -kv[0])))


def pack(fp: frozenset[int]) -> bytes:
    return array("H", sorted(fp)).tobytes()


def unpack(b: bytes) -> frozenset[int]:
    a = array("H")
    a.frombytes(b)
    return frozenset(a)


def score(query_fp: frozenset[int], note_fp: frozenset[int]) -> float:
    return len(query_fp & note_fp) / len(query_fp) if query_fp else 0.0


def kc_familiarity(note_fps) -> dict[int, int]:
    """How many stored notes each KC is active in."""
    counts: dict[int, int] = {}
    for fp in note_fps:
        for k in fp:
            counts[k] = counts.get(k, 0) + 1
    return counts


def habituation_weights(familiarity: dict[int, int], n_notes: int, query_fp: frozenset[int]) -> dict[int, float]:
    """Weight each query KC by how rarely it fires across stored notes.

    Engineered analogy of KC→MBON depression for familiar odours: a KC active in many memories says little,
    a rarely active KC is distinctive. (Same maths as IDF; the biology is an inspiration, not a simulation.)
    """
    return {k: math.log((n_notes + 1) / (familiarity.get(k, 0) + 1)) for k in query_fp}


def habituation(note_fps, query_fp: frozenset[int]) -> dict[int, float]:
    fps = list(note_fps)
    return habituation_weights(kc_familiarity(fps), len(fps), query_fp)


def weighted_score(query_fp: frozenset[int], note_fp: frozenset[int], weights: dict[int, float],
                   total: float | None = None) -> float:
    total = sum(weights.values()) if total is None else total
    return sum(weights[k] for k in query_fp & note_fp) / total if total > 0 else 0.0
