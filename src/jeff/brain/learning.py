"""How JEFF evolves: owner feedback → dopamine-style changes at Kenyon-cell output synapses.

Real: which Kenyon cells synapse onto mushroom-body output neurons (FlyWire KC→MBON wiring).
Engineered: the update rule. Each rating of a memory nudges the output weight of every KC in that
memory's fingerprint (reward +1 for "good", -1 for "bad"/"wrong"), bounded to [0, 2] and starting at 1.
Similar memories share KCs, so a rating also shifts memories that smell alike: that is the learning.

The learned state is never stored on its own. It is replayed from `feedback.jsonl` in the journal, so
the brain's whole learning history is versioned in git and reproducible. Rule version: RULE.
"""

from __future__ import annotations

import json
import re
from dataclasses import dataclass, field
from pathlib import Path

RULE = "kc-mbon-v1"
LEARNING_RATE = 0.1
W_MIN, W_MAX = 0.0, 2.0
RANK_ALPHA = 0.1  # how much learned value may move a ranking (bounded; never overrides scope or status)
REWARD = {"good": 1.0, "bad": -1.0, "wrong": -1.0}
FEEDBACK_FILE = "feedback.jsonl"


@dataclass
class Brain:
    weights: dict[int, float] = field(default_factory=dict)
    events: int = 0
    learnable: frozenset[int] = frozenset()

    def value(self, fp: frozenset[int]) -> float:
        """Learned value of a memory in [-1, 1]: mean change of its KCs' output weights."""
        ks = [k for k in fp if k in self.learnable]
        if not ks:
            return 0.0
        return sum(self.weights.get(k, 1.0) - 1.0 for k in ks) / len(ks)

    def apply(self, fp: frozenset[int], reward: float) -> int:
        changed = 0
        for k in fp:
            if k not in self.learnable:
                continue
            old = self.weights.get(k, 1.0)
            new = min(W_MAX, max(W_MIN, old + LEARNING_RATE * reward))
            if new != old:
                self.weights[k] = new
                changed += 1
        self.events += 1
        return changed


def learnable_kcs(circuit) -> frozenset[int]:
    """KCs that actually synapse onto at least one MBON in the real wiring."""
    return frozenset(int(k) for k, _m, _w in circuit.info.get("kc_mbon", []))


def read_feedback(journal_root: Path) -> list[dict]:
    f = journal_root / FEEDBACK_FILE
    if not f.exists():
        return []
    out = []
    for line in f.read_text(encoding="utf-8").splitlines():
        if line.strip():
            try:
                out.append(json.loads(line))
            except json.JSONDecodeError:
                continue
    return out


def append_feedback(journal_root: Path, event: dict) -> str:
    f = journal_root / FEEDBACK_FILE
    with f.open("a", encoding="utf-8", newline="\n") as fh:
        fh.write(json.dumps(event, ensure_ascii=False, sort_keys=True) + "\n")
    return FEEDBACK_FILE


def clean_reason(reason: str) -> str:
    return re.sub(r"\s+", " ", reason).strip()[:200]


def replay(circuit, fingerprints: dict[str, frozenset[int]], events: list[dict]) -> Brain:
    """Rebuild learned weights from the feedback log. Feedback on forgotten memories is skipped."""
    brain = Brain(learnable=learnable_kcs(circuit))
    for e in events:
        fp = fingerprints.get(e.get("id", ""))
        reward = REWARD.get(e.get("action", ""))
        if fp is not None and reward is not None:
            brain.apply(fp, reward)
    return brain


def rerank(hits: list, values: dict[str, float]) -> list:
    """Bounded re-ranking: rank score 1/(i+1) plus RANK_ALPHA x learned value."""
    scored = [(1.0 / (i + 1) + RANK_ALPHA * values.get(h.id, 0.0), -i, h) for i, h in enumerate(hits)]
    return [h for *_, h in sorted(scored, key=lambda t: (t[0], t[1]), reverse=True)]
