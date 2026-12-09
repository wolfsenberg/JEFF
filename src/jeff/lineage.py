"""Decision lineage: how a memory changed over time.

Built only from the journal: each memory saved with `supersedes` names the memory it replaced, so every change of
mind is a chain, oldest to newest, with dates, the agent that saved each step and the reason (the new memory's
body). Plain software, no fly: reading these links needs no model.
"""

from __future__ import annotations

import re

from .notes import Note
from .search import STOPWORDS

SUFFIXES = ("ations", "ation", "ings", "ing", "ed", "ies", "es", "s")
# Decision titles almost all start with "Use ...", so "use" says nothing about which option was chosen.
# (Found by lineage_v1 run 1: "what lidar does borealis use?" was flagged against "Use a USB hub ...".)
FILLER = {"use", "uses", "used", "using"}
TITLE_MATCH = 0.5  # share of title words in common to call a new memory a return to an old option
BODY_MATCH = 0.35


class Lineage:
    def __init__(self, notes: list[Note]):
        self.by_id = {n.id: n for n in notes}
        self.successor = {n.supersedes: n for n in notes if n.supersedes and n.supersedes in self.by_id}

    def chain(self, note: Note) -> list[Note]:
        """Every version of this memory, oldest first."""
        seen = {note.id}
        back: list[Note] = []
        cur = note
        while cur.supersedes in self.by_id and cur.supersedes not in seen:
            cur = self.by_id[cur.supersedes]
            seen.add(cur.id)
            back.insert(0, cur)
        fwd: list[Note] = []
        cur = note
        while cur.id in self.successor and self.successor[cur.id].id not in seen:
            cur = self.successor[cur.id]
            seen.add(cur.id)
            fwd.append(cur)
        return [*back, note, *fwd]

    def head(self, note: Note) -> Note:
        return self.chain(note)[-1]

    def chains(self, notes: list[Note]) -> list[list[Note]]:
        """Distinct chains for these memories, in the order first met."""
        out, heads = [], set()
        for n in notes:
            c = self.chain(n)
            if c[-1].id not in heads:
                heads.add(c[-1].id)
                out.append(c)
        return out

    def changes(self, scopes: list[str] | None = None, limit: int = 3) -> list[tuple[Note, Note]]:
        """Most recent changes of mind as (replaced, replacement), newest first."""
        pairs = [(self.by_id[n.supersedes], n) for n in self.by_id.values()
                 if n.supersedes in self.by_id and (scopes is None or n.scope in scopes)]
        return sorted(pairs, key=lambda p: p[1].created, reverse=True)[:limit]


def words(text: str) -> set[str]:
    out = set()
    for w in re.findall(r"[a-z0-9]+", text.lower()):
        if w in STOPWORDS or w in FILLER or len(w) < 3:
            continue
        for suf in SUFFIXES:
            if w.endswith(suf) and len(w) - len(suf) >= 3:
                w = w[: -len(suf)]
                break
        out.add(w)
    return out


def jaccard(a: set[str], b: set[str]) -> float:
    return len(a & b) / len(a | b) if a and b else 0.0


def returns_to(draft: Note, notes: list[Note], lineage: Lineage) -> list[dict]:
    """Superseded memories that this draft looks like a return to. A draft closer to the current decision than to
    the old one is a refinement, not a return, and is not flagged."""
    dt, db = words(draft.title), words(f"{draft.title} {draft.body}")
    known = vocabulary(notes, [draft.scope])
    found = []
    for old in lineage.by_id.values():
        if old.status != "superseded" or old.scope != draft.scope:
            continue
        head = lineage.head(old)
        if head.id == old.id or head.status != "active":
            continue
        t_sim, b_sim = jaccard(dt, words(old.title)), jaccard(db, words(f"{old.title} {old.body}"))
        # A draft is a full sentence and shares stray words with old reasons by chance, so here the left-behind
        # word must be part of the old option's name (its title), not only its body.
        names_old = bool(left_behind(f"{draft.title} {draft.body}", old, head, known) & words(old.title))
        if t_sim < TITLE_MATCH and b_sim < BODY_MATCH and not names_old:
            continue
        if jaccard(db, words(f"{head.title} {head.body}")) >= max(t_sim, b_sim):
            continue  # closer to what you decided later: a refinement
        found.append({"old": old, "head": head, "score": round(max(t_sim, b_sim, 0.3 if names_old else 0.0), 2)})
    found.sort(key=lambda f: -f["score"])
    return found[:2]


def left_behind(query: str, old: Note, head: Note, known: set[str] | frozenset = frozenset()) -> set[str]:
    """Words of the question that belong to the replaced option and to no current memory: what the owner left
    behind ("sqlite" in "should we use sqlite?" after moving to Postgres). Words still used by any active memory
    (`known`), such as the project name or "store", are only shared context and do not count.
    (Rule tightened after the independent lineage_v2 cases showed 6/10 false alarms from such words.)"""
    return words(query) & (words(f"{old.title} {old.body}") - words(f"{head.title} {head.body}") - known)


def vocabulary(notes: list[Note], scopes: list[str] | None) -> set[str]:
    """Every word used by an active memory in these scopes."""
    out: set[str] = set()
    for n in notes:
        if n.status == "active" and (scopes is None or n.scope in scopes):
            out |= words(f"{n.title} {n.body} {' '.join(n.tags)}")
    return out


def describe_change(old: Note, new: Note, width: int = 140) -> str:
    reason = re.sub(r"\s+", " ", new.body).strip()
    reason = reason if len(reason) <= width else reason[: width - 1] + "…"
    return (f"\"{old.title}\" was replaced on {new.created[:10]} by \"{new.title}\" [{new.id}]"
            + (f" because: {reason}" if reason else ""))
