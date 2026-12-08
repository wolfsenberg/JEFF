"""`jeff lab`: does the real fly wiring help? Compares engines on a fixed synthetic case set.

Engines: fts (keyword baseline), fly (real wiring), fly-shuffled (degree-preserving rewiring, several seeds),
hybrid (rank fusion of fts + fly) and hybrid-shuffled. Parameters are tuned on the dev split only, with the
real circuit, then frozen; the test split is reported as held-out.
"""

from __future__ import annotations

import itertools
import json
import sqlite3
import statistics
import tempfile
import time
from dataclasses import asdict, replace
from pathlib import Path

from .. import search
from ..notes import Note, content_hash
from .mushroom import Circuit, Params

SHUFFLE_SEEDS = (1, 2, 3, 4, 5)
GRID = {
    "pn_per_feature": (2, 4),
    "trigram_weight": (0.0, 0.5),
    "note_active": (0.10, 0.20, 0.30),
    "query_active": (0.05, 0.10),
    "threshold": (0.15, 0.25, 0.35),
}


def load_cases(path: Path) -> dict:
    data = json.loads(path.read_text(encoding="utf-8"))
    notes = []
    for n in data["notes"]:
        scope = f"project:{n['project']}" if n["project"] else "global"
        notes.append(Note(id=n["key"], type=n["type"], title=n["title"], body=n["body"], scope=scope,
                          tags=n["tags"], source="synthetic", created="2026-01-01T00:00:00Z",
                          hash=content_hash(n["title"], n["body"])))
    notes += distractors(data.get("distractors"))
    data["note_objs"] = notes
    return data


VERBS = ("check", "update", "fix", "document", "review", "measure", "move", "split", "rename", "test", "tune", "clean up")
TYPES = ("fact", "task", "lesson", "decision")


def distractors(spec: dict | None) -> list[Note]:
    """Deterministic filler notes built from each project's vocabulary."""
    if not spec:
        return []
    import random

    rng = random.Random(spec["seed"])
    out = []
    for project, vocab in spec["vocab"].items():
        for i in range(spec["per_project"]):
            w = rng.sample(vocab, 7)
            title = f"{rng.choice(VERBS).capitalize()} the {w[0]} {w[1]} for {w[2]}"
            body = (f"The {w[3]} {w[4]} needs a look after the last change to {w[0]}. "
                    f"Next time {rng.choice(VERBS)} the {w[5]} before touching {w[6]}.")
            out.append(Note(id=f"x-{project}-{i}", type=rng.choice(TYPES), title=title, body=body,
                            scope=f"project:{project}", tags=[], source="synthetic",
                            created="2026-01-01T00:00:00Z", hash=content_hash(title, body)))
    return out


def scopes_for(q: dict) -> list[str]:
    return ["global", f"project:{q['project']}"]


class Bench:
    def __init__(self, cases: dict, workdir: Path):
        self.cases = cases
        self.notes = cases["note_objs"]
        self.root = workdir
        self.con = search.sync(workdir / "fts.sqlite3", self.notes, workdir)
        self.memo: dict = {}  # in-memory fingerprints per (circuit, params)

    def run(self, engine: str, circuit: Circuit | None, params: Params | None, split: str) -> dict:
        # Warm the fingerprint cache for every scope so timings measure queries, not indexing.
        for project in {q["project"] for q in self.cases["queries"]}:
            self.query(engine, circuit, params, {"q": "warm up", "project": project})
        rows = []
        for q in (q for q in self.cases["queries"] if q["split"] == split):
            t = time.perf_counter()
            hits = self.query(engine, circuit, params, q)
            ms = (time.perf_counter() - t) * 1000
            ids = [h.id for h in hits]
            rows.append({"q": q, "ids": ids, "ms": ms})
        return metrics(rows, self.notes)

    def query(self, engine, circuit, params, q):
        scopes = scopes_for(q)
        fts = lambda: search.search(self.con, q["q"], scopes, 20)  # noqa: E731
        fly = lambda: search.fly_search(self.con, circuit, params, self.notes, self.root, q["q"], scopes, 20,  # noqa: E731
                                        memo=self.memo)
        if engine == "fts":
            return fts()[:5]
        if engine == "fly":
            return fly()[:5]
        if engine == "hybrid":
            return search.fuse(fts(), fly(), limit=5)
        raise ValueError(engine)


def metrics(rows: list[dict], notes: list[Note]) -> dict:
    scope_of = {n.id: n.scope for n in notes}
    ans = [r for r in rows if r["q"]["expect"]]
    unans = [r for r in rows if not r["q"]["expect"]]
    recall = [1.0 if any(e in r["ids"][:5] for e in r["q"]["expect"]) else 0.0 for r in ans]
    rr = []
    for r in ans:
        ranks = [r["ids"].index(e) + 1 for e in r["q"]["expect"] if e in r["ids"][:5]]
        rr.append(1.0 / min(ranks) if ranks else 0.0)
    leaks = sum(1 for r in rows for i in r["ids"] if scope_of[i] not in scopes_for(r["q"]))
    by_kind: dict[str, list[float]] = {}
    for r, v in zip(ans, recall):
        by_kind.setdefault(r["q"]["kind"], []).append(v)
    ms = sorted(r["ms"] for r in rows)
    return {
        "queries": len(rows),
        "recall@5": round(statistics.mean(recall), 3) if recall else None,
        "mrr@5": round(statistics.mean(rr), 3) if rr else None,
        "abstain_correct": round(statistics.mean(1.0 if not r["ids"] else 0.0 for r in unans), 3) if unans else None,
        "false_abstain": sum(1 for r in ans if not r["ids"]),
        "scope_leaks": leaks,
        "recall_by_kind": {k: round(statistics.mean(v), 2) for k, v in sorted(by_kind.items())},
        "p50_ms": round(ms[len(ms) // 2], 2),
        "p95_ms": round(ms[min(len(ms) - 1, int(len(ms) * 0.95))], 2),
    }


def objective(m: dict) -> float:
    return 0.7 * (m["mrr@5"] or 0) + 0.3 * (m["abstain_correct"] or 0)


def tune(bench: Bench, circuit: Circuit, engine: str, log) -> tuple[Params, dict]:
    best: tuple[float, Params, dict] | None = None
    keys = list(GRID)
    for combo in itertools.product(*(GRID[k] for k in keys)):
        p = replace(Params(), **dict(zip(keys, combo)))
        m = bench.run(engine, circuit, p, "dev")
        s = objective(m)
        if best is None or s > best[0]:
            best = (s, p, m)
    log(f"  tuned {engine} on dev: {best[1].tag()} thr={best[1].threshold} (objective {best[0]:.3f})")
    return best[1], best[2]


def average(ms: list[dict]) -> dict:
    out = dict(ms[0])
    for k in ("recall@5", "mrr@5", "abstain_correct", "p50_ms", "p95_ms"):
        vals = [m[k] for m in ms if m[k] is not None]
        out[k] = round(statistics.mean(vals), 3) if vals else None
        if k in ("recall@5", "mrr@5") and len(vals) > 1:
            out[k + "_sd"] = round(statistics.stdev(vals), 3)
    out["false_abstain"] = round(statistics.mean(m["false_abstain"] for m in ms), 1)
    out["scope_leaks"] = max(m["scope_leaks"] for m in ms)
    kinds = ms[0]["recall_by_kind"].keys()
    out["recall_by_kind"] = {k: round(statistics.mean(m["recall_by_kind"][k] for m in ms), 2) for k in kinds}
    return out


def run_lab(circuit_file: Path, cases_file: Path, out_dir: Path, log=print) -> Path:
    cases = load_cases(cases_file)
    real = Circuit.load(circuit_file)
    shuffled = [real.shuffled(s) for s in SHUFFLE_SEEDS]
    results: dict[str, dict] = {}
    with tempfile.TemporaryDirectory() as tmp:
        bench = Bench(cases, Path(tmp))
        log("  tuning on dev split (real wiring only)…")
        p_fly, _ = tune(bench, real, "fly", log)
        p_hyb, _ = tune(bench, real, "hybrid", log)
        for split in ("dev", "test"):
            results[f"{split}/fts"] = bench.run("fts", None, None, split)
            results[f"{split}/fly"] = bench.run("fly", real, p_fly, split)
            results[f"{split}/fly-shuffled"] = average([bench.run("fly", c, p_fly, split) for c in shuffled])
            results[f"{split}/hybrid"] = bench.run("hybrid", real, p_hyb, split)
            results[f"{split}/hybrid-shuffled"] = average([bench.run("hybrid", c, p_hyb, split) for c in shuffled])
        bench.con.close()

    stamp = time.strftime("%Y-%m-%d")
    out_dir.mkdir(parents=True, exist_ok=True)
    payload = {
        "case_set": cases["name"], "date": stamp, "notes": len(cases["note_objs"]),
        "queries": {s: sum(1 for q in cases["queries"] if q["split"] == s) for s in ("dev", "test")},
        "circuit": {"label": real.label, **real.info.get("counts", {})},
        "params": {"fly": asdict(p_fly), "hybrid": asdict(p_hyb)},
        "shuffle_seeds": list(SHUFFLE_SEEDS), "results": results,
    }
    jpath = out_dir / f"{cases['name']}-{stamp}.json"
    jpath.write_text(json.dumps(payload, indent=1), encoding="utf-8")
    mpath = out_dir / f"{cases['name']}-{stamp}.md"
    mpath.write_text(render(payload), encoding="utf-8", newline="\n")
    return mpath


def render(p: dict) -> str:
    def row(name: str, m: dict) -> str:
        sd = lambda k: f" ±{m[k + '_sd']}" if k + "_sd" in m else ""  # noqa: E731
        return (f"| {name} | {m['recall@5']}{sd('recall@5')} | {m['mrr@5']}{sd('mrr@5')} | {m['abstain_correct']} "
                f"| {m['false_abstain']} | {m['scope_leaks']} | {m['p50_ms']} | {m['p95_ms']} |")

    head = ("| Engine | Recall@5 | MRR@5 | Abstain correct | False abstain | Scope leaks | p50 ms | p95 ms |\n"
            "| --- | --- | --- | --- | --- | --- | --- | --- |")
    c = p["circuit"]
    lines = [
        f"# Mushroom-body search benchmark: {p['case_set']} ({p['date']})", "",
        "Generated by `jeff lab`. Synthetic notes and queries only. Measured, not curated: failures are reported as-is.", "",
        f"- Notes: {p['notes']} · queries: dev {p['queries']['dev']}, test {p['queries']['test']} (held out)",
        f"- Circuit: FlyWire v783, {c.get('pn_with_kc_output')} projection neurons → {c.get('kc_with_pn_input')} Kenyon cells, "
        f"{c.get('pn_kc_edges')} connections, {c.get('pn_kc_synapses')} synapses",
        f"- Shuffled control: same degrees and weights, random pairing, seeds {p['shuffle_seeds']} (mean ± sd)",
        f"- Parameters tuned on dev with the real circuit, then frozen: fly `{p['params']['fly']}`, hybrid `{p['params']['hybrid']}`",
        "",
    ]
    for split in ("test", "dev"):
        lines += [f"## {'Held-out test' if split == 'test' else 'Dev (used for tuning)'}", "", head]
        for eng in ("fts", "fly", "fly-shuffled", "hybrid", "hybrid-shuffled"):
            lines.append(row(eng, p["results"][f"{split}/{eng}"]))
        lines += ["", "Recall@5 by query kind:", "",
                  "| Engine | " + " | ".join(p["results"][f"{split}/fts"]["recall_by_kind"]) + " |",
                  "| --- |" + " --- |" * len(p["results"][f"{split}/fts"]["recall_by_kind"])]
        for eng in ("fts", "fly", "fly-shuffled", "hybrid", "hybrid-shuffled"):
            lines.append(f"| {eng} | " + " | ".join(str(v) for v in p["results"][f"{split}/{eng}"]["recall_by_kind"].values()) + " |")
        lines.append("")
    lines += [
        "## How to read this", "",
        "- **fly vs fly-shuffled** answers the research question: does the real wiring beat a rewired brain with the same statistics?",
        "- **fly vs fts** says whether the fly is a usable search engine on its own.",
        "- **hybrid** says whether the fly adds anything on top of keyword search.",
        "- With fewer than 30 held-out queries, differences of a few points are within noise.",
    ]
    return "\n".join(lines) + "\n"
