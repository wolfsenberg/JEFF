"""`jeff bench locomo`: retrieval on a public benchmark, LoCoMo (Maharana et al., ACL 2024, snap-research/locomo).

Each conversation turn becomes one memory in that conversation's own journal; each question is asked against it.
A question is a hit when a turn labelled as evidence is in the top k. Category 5 (adversarial: the answer is not in
the conversation) is excluded, as is usual for retrieval scoring. Nothing is tuned on LoCoMo: the fly uses its
saved settings as they are.

The data (CC BY-NC 4.0) is downloaded once from a pinned commit, checked by SHA-256 and kept outside git;
reports contain scores only.
"""

from __future__ import annotations

import hashlib
import json
import re
import sqlite3
import statistics
import time
import urllib.request
from dataclasses import asdict, replace
from pathlib import Path

from . import search
from .notes import Note, content_hash

LOCOMO = {
    "url": "https://raw.githubusercontent.com/snap-research/locomo/3eb6f2c585f5e1699204e3c3bdf7adc5c28cb376/data/locomo10.json",
    "sha256": "79fa87e90f04081343b8c8debecb80a9a6842b76a7aa537dc9fdf651ea698ff4",
    "bytes": 2805274,
    "license": "CC BY-NC 4.0",
    "cite": "Maharana et al., Evaluating Very Long-Term Conversational Memory of LLM Agents, ACL 2024",
}
CATEGORIES = {1: "multi-hop", 2: "temporal", 3: "open-domain", 4: "single-hop"}  # 5 = adversarial, excluded
EVIDENCE_RE = re.compile(r"D:?(\d+):(\d+)")
KS = (5, 10)
SHUFFLE_SEEDS = (1, 2, 3)


def locomo_file(home: Path) -> Path:
    return home / "bench" / "raw" / "locomo10.json"


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def download(home: Path, log=print) -> Path:
    dest = locomo_file(home)
    if dest.exists() and sha256(dest) == LOCOMO["sha256"]:
        return dest
    dest.parent.mkdir(parents=True, exist_ok=True)
    tmp = dest.with_suffix(".part")
    log(f"  downloading LoCoMo ({LOCOMO['bytes'] / 1e6:.1f} MB, {LOCOMO['license']}) from a pinned commit…")
    with urllib.request.urlopen(LOCOMO["url"], timeout=60) as r, tmp.open("wb") as f:  # noqa: S310 - fixed https URL
        while chunk := r.read(1 << 16):
            f.write(chunk)
    if sha256(tmp) != LOCOMO["sha256"]:
        tmp.unlink(missing_ok=True)
        raise ValueError("LoCoMo checksum mismatch; file discarded")
    tmp.replace(dest)
    return dest


def load(path: Path) -> list[dict]:
    """Conversations as {id, notes, queries}; malformed evidence labels are counted, not guessed."""
    out = []
    for sample in json.loads(path.read_text(encoding="utf-8")):
        conv = sample["conversation"]
        notes, ids = [], set()
        for key, turns in conv.items():
            m = re.fullmatch(r"session_(\d+)", key)
            if not m or not isinstance(turns, list):
                continue
            when = conv.get(f"{key}_date_time", "")
            for t in turns:
                text = t.get("text", "")
                if t.get("blip_caption"):
                    text += f" [shares a photo: {t['blip_caption']}]"
                body = f"{t['speaker']}: {text}" + (f" ({when})" if when else "")
                notes.append(Note(id=t["dia_id"], type="fact", title="", body=body, scope="global", tags=[],
                                  source="locomo", created="2023-01-01T00:00:00Z", hash=content_hash("", body)))
                ids.add(t["dia_id"])
        queries, skipped = [], 0
        for qa in sample["qa"]:
            if qa.get("category") not in CATEGORIES:
                continue
            ev = {f"D{a}:{b}" for raw in qa.get("evidence", []) for a, b in EVIDENCE_RE.findall(raw)} & ids
            if not ev:
                skipped += 1
                continue
            queries.append({"q": qa["question"], "evidence": ev, "category": CATEGORIES[qa["category"]]})
        out.append({"id": sample["sample_id"], "notes": notes, "queries": queries, "skipped": skipped})
    return out


def _rank(engine: str, con, notes, root, circuit, params, memo, q: str) -> list[str]:
    if engine == "fts":
        return [h.id for h in search.search(con, q, None, max(KS))]
    fly = search.fly_search(con, circuit, params, notes, root, q, None, max(KS), memo=memo)
    if engine == "fly":
        return [h.id for h in fly]
    return [h.id for h in search.fuse(search.search(con, q, None, 20), fly, limit=max(KS))]


def run(convs: list[dict], engine: str, circuit=None, params=None, workdir: Path | None = None) -> dict:
    rows = []
    for conv in convs:
        con = search.sync(Path(":memory:") if workdir is None else workdir / f"{conv['id']}.sqlite3",
                          conv["notes"], Path("."))
        memo: dict = {}
        if engine != "fts":  # fingerprint the conversation before timing queries
            _rank(engine, con, conv["notes"], Path("."), circuit, params, memo, "warm up")
        for q in conv["queries"]:
            t = time.perf_counter()
            ids = _rank(engine, con, conv["notes"], Path("."), circuit, params, memo, q["q"])
            rows.append({"ids": ids, "q": q, "ms": (time.perf_counter() - t) * 1000})
        con.close()
    return metrics(rows)


def metrics(rows: list[dict]) -> dict:
    def rec(k, rs, need_all=False):
        f = all if need_all else any
        return round(statistics.mean(1.0 if f(e in r["ids"][:k] for e in r["q"]["evidence"]) else 0.0 for r in rs), 3)

    rr = []
    for r in rows:
        ranks = [r["ids"].index(e) + 1 for e in r["q"]["evidence"] if e in r["ids"][:10]]
        rr.append(1.0 / min(ranks) if ranks else 0.0)
    ms = sorted(r["ms"] for r in rows)
    by_cat = {c: [r for r in rows if r["q"]["category"] == c] for c in CATEGORIES.values()}
    return {
        "questions": len(rows),
        **{f"recall@{k}": rec(k, rows) for k in KS},
        "all_evidence@10": rec(10, rows, need_all=True),
        "mrr@10": round(statistics.mean(rr), 3),
        "empty_answers": sum(1 for r in rows if not r["ids"]),
        "recall@10_by_category": {c: rec(10, rs) for c, rs in by_cat.items() if rs},
        "p50_ms": round(ms[len(ms) // 2], 2),
    }


def chance(convs: list[dict], k: int = 10) -> float:
    """Expected recall@k of a random ranking: P(at least one evidence turn among k random turns)."""
    from math import comb

    vals = []
    for conv in convs:
        n = len(conv["notes"])
        for q in conv["queries"]:
            e = len(q["evidence"])
            vals.append(1 - comb(n - e, k) / comb(n, k) if n - e >= k else 1.0)
    return round(statistics.mean(vals), 3)


def run_locomo(home: Path, circuit_file: Path, params, out_dir: Path, log=print) -> Path:
    path = download(home, log)
    convs = load(path)
    n_q = sum(len(c["queries"]) for c in convs)
    log(f"  {len(convs)} conversations · {sum(len(c['notes']) for c in convs)} turns · {n_q} questions "
        f"({sum(c['skipped'] for c in convs)} skipped: unusable evidence labels)")
    results: dict[str, dict] = {}
    t0 = time.perf_counter()
    log("  keyword search…")
    results["keyword (SQLite FTS5 / BM25)"] = run(convs, "fts")
    used = None
    if circuit_file.exists():
        from .brain.mushroom import Circuit

        real = Circuit.load(circuit_file)
        ranking_only = replace(params, threshold=0.0)
        used = {"saved settings": asdict(params)}
        log("  fly, real wiring…")
        results["fly, real wiring"] = run(convs, "fly", real, params)
        log("  fly, real wiring, ranking only (no threshold)…")
        results["fly, real wiring, ranking only"] = run(convs, "fly", real, ranking_only)
        shuffled = []
        for s in SHUFFLE_SEEDS:
            log(f"  fly, shuffled wiring (seed {s}), ranking only…")
            shuffled.append(run(convs, "fly", real.shuffled(s), ranking_only))
        results["fly, shuffled wiring, ranking only"] = _avg(shuffled)
        log("  hybrid (keyword + fly)…")
        results["hybrid (keyword + real fly)"] = run(convs, "hybrid", real, ranking_only)
    stamp = time.strftime("%Y-%m-%d")
    payload = {"benchmark": "LoCoMo (locomo10)", "date": stamp, "source": LOCOMO, "conversations": len(convs),
               "turns": sum(len(c["notes"]) for c in convs), "questions": n_q,
               "skipped": sum(c["skipped"] for c in convs), "chance_recall@10": chance(convs),
               "fly_params": used, "minutes": round((time.perf_counter() - t0) / 60, 1), "results": results}
    out_dir.mkdir(parents=True, exist_ok=True)
    jpath = out_dir / f"locomo-{stamp}.json"
    jpath.write_text(json.dumps(payload, indent=1), encoding="utf-8")
    mpath = jpath.with_suffix(".md")
    mpath.write_text(render(payload), encoding="utf-8", newline="\n")
    return mpath


def _avg(ms: list[dict]) -> dict:
    out = dict(ms[0])
    for k in ("recall@5", "recall@10", "all_evidence@10", "mrr@10", "p50_ms"):
        vals = [m[k] for m in ms]
        out[k] = round(statistics.mean(vals), 3)
        if len(vals) > 1 and k != "p50_ms":
            out[k + "_sd"] = round(statistics.stdev(vals), 3)
    out["empty_answers"] = round(statistics.mean(m["empty_answers"] for m in ms), 1)
    out["recall@10_by_category"] = {c: round(statistics.mean(m["recall@10_by_category"][c] for m in ms), 3)
                                    for c in ms[0]["recall@10_by_category"]}
    return out


def render(p: dict) -> str:
    def sd(m, k):
        return f" ±{m[k + '_sd']}" if k + "_sd" in m else ""

    lines = [
        f"# Public benchmark: {p['benchmark']} ({p['date']})", "",
        f"Generated by `jeff bench locomo`. Data: {p['source']['cite']}, {p['source']['license']}, pinned commit, "
        "SHA-256 checked, not redistributed. Scores only.", "",
        f"- {p['conversations']} conversations, {p['turns']} turns (one memory per turn), {p['questions']} questions "
        f"(categories 1-4; adversarial category 5 excluded; {p['skipped']} skipped for unusable evidence labels)",
        "- Hit: a labelled evidence turn is in the top k. Turn-level retrieval; nothing tuned on LoCoMo.",
        f"- Chance level (random ranking), recall@10: {p['chance_recall@10']}",
        f"- Fly settings (frozen, from `jeff lab` on synthetic data): `{p['fly_params']}`" if p["fly_params"] else
        "- Fly: brain not built, skipped",
        "", "| Engine | Recall@5 | Recall@10 | All evidence@10 | MRR@10 | Empty answers | p50 ms |",
        "| --- | --- | --- | --- | --- | --- | --- |",
    ]
    for name, m in p["results"].items():
        lines.append(f"| {name} | {m['recall@5']}{sd(m, 'recall@5')} | {m['recall@10']}{sd(m, 'recall@10')} | "
                     f"{m['all_evidence@10']} | {m['mrr@10']}{sd(m, 'mrr@10')} | {m['empty_answers']} | {m['p50_ms']} |")
    cats = list(next(iter(p["results"].values()))["recall@10_by_category"])
    lines += ["", "Recall@10 by question category:", "", "| Engine | " + " | ".join(cats) + " |",
              "| --- |" + " --- |" * len(cats)]
    for name, m in p["results"].items():
        lines.append(f"| {name} | " + " | ".join(str(m["recall@10_by_category"][c]) for c in cats) + " |")
    lines += ["", "## How to read this", "",
              "- JEFF is built for short memories you approve, not raw chat transcripts; this measures the search "
              "engines on someone else's data, at the granularity of single turns.",
              "- Scores from other tools are only comparable if they also score turn-level retrieval of the "
              "labelled evidence on categories 1-4.",
              "- **real vs shuffled wiring** (both ranking only) is the fly control, as in `jeff lab`.", ""]
    return "\n".join(lines)


# ---------- token cost: what JEFF puts into an agent's context ----------

def approx_tokens(text: str) -> int:
    """Rough token estimate (characters / 4). Exact counts depend on each model's tokenizer."""
    return -(-len(text) // 4)


def run_tokens(cases_file: Path, out_dir: Path, log=print) -> Path:
    """Measure JEFF's context cost on a realistic synthetic journal (the `jeff lab` case set, 935 memories)."""
    import contextlib
    import os
    import subprocess
    import tempfile

    from . import mcp
    from . import notes as N
    from .brain import lab

    cases = lab.load_cases(cases_file)
    skills_dir = Path(__file__).parent / "skills"
    descriptions, bodies = [], []
    for f in sorted(skills_dir.glob("*/SKILL.md")):
        text = f.read_text(encoding="utf-8")
        m = re.search(r"^description:\s*(.+)$", text, re.M)
        if not re.search(r"^disable-model-invocation:\s*true", text, re.M):
            descriptions.append(m.group(1) if m else "")  # user-only skills are not in the model's context
        bodies.append(text)

    sniffs, recalls, recalls_json = [], [], []
    keys = ("JEFF_HOME", "JEFF_JOURNAL", "GIT_AUTHOR_NAME", "GIT_AUTHOR_EMAIL", "GIT_COMMITTER_NAME", "GIT_COMMITTER_EMAIL")
    saved = {k: os.environ.get(k) for k in keys}
    cwd = Path.cwd()
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        os.environ.update({"JEFF_HOME": str(root / "home"), "JEFF_JOURNAL": str(root / "journal"),
                           "GIT_AUTHOR_NAME": "jeff-bench", "GIT_COMMITTER_NAME": "jeff-bench",
                           "GIT_AUTHOR_EMAIL": "bench@example.invalid", "GIT_COMMITTER_EMAIL": "bench@example.invalid"})
        try:
            mcp.run_cli(["init"])
            journal = root / "journal"
            for n in cases["note_objs"]:
                path = journal / N.rel_path(n)
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_text(N.render(n), encoding="utf-8", newline="\n")
            subprocess.run(["git", "-C", str(journal), "add", "-A"], check=True, capture_output=True)
            subprocess.run(["git", "-C", str(journal), "commit", "-q", "-m", "bench"], check=True, capture_output=True)
            log(f"  journal with {len(cases['note_objs'])} memories ready")
            vocab = (cases.get("distractors") or {}).get("vocab", {})
            for project in sorted({q["project"] for q in cases["queries"]}):
                proj = root / project
                proj.mkdir()
                subprocess.run(["git", "init", "-q", "-b", "main", str(proj)], check=True, capture_output=True)
                (proj / "README.md").write_text(f"# {project}\n{' '.join(vocab.get(project, [])[:12])}\n", encoding="utf-8")
                os.chdir(proj)
                sniffs.append(mcp.run_cli(["sniff", "--hook"])[1])
                for q in (q for q in cases["queries"] if q["project"] == project):
                    recalls.append(mcp.run_cli(["recall", q["q"]])[1])
                    recalls_json.append(mcp.call_tool("jeff_recall", {"query": q["q"]})[0])
                os.chdir(cwd)
        finally:
            os.chdir(cwd)
            for k, v in saved.items():
                if v is None:
                    os.environ.pop(k, None)
                else:
                    os.environ[k] = v

    def stats(texts):
        toks = sorted(approx_tokens(t) for t in texts)
        return {"n": len(toks), "mean": round(statistics.mean(toks)), "p95": toks[min(len(toks) - 1, int(len(toks) * 0.95))],
                "max": toks[-1]}

    rows = {
        "Session start (`jeff sniff --hook`), once per session": stats(sniffs),
        "One recall (`/jeff-recall`, text)": stats(recalls),
        "One recall (`jeff_recall` over MCP, JSON)": stats(recalls_json),
        f"Descriptions of the {len(descriptions)} model-invocable skills (always in context)":
            stats(["\n".join(descriptions)]),
        "One skill body (only when invoked), largest": stats([max(bodies, key=len)]),
        "MCP tool definitions (per request, MCP clients only)": stats([json.dumps(mcp.TOOLS)]),
    }
    stamp = time.strftime("%Y-%m-%d")
    payload = {"benchmark": "context cost", "date": stamp, "memories": len(cases["note_objs"]),
               "queries": len(recalls), "projects": len(sniffs), "method": "approx tokens = characters / 4",
               "rows": rows}
    out_dir.mkdir(parents=True, exist_ok=True)
    jpath = out_dir / f"tokens-{stamp}.json"
    jpath.write_text(json.dumps(payload, indent=1), encoding="utf-8")
    lines = [f"# Context cost ({stamp})", "",
             "Generated by `jeff bench tokens`. How much of an agent's context JEFF uses, measured on the `jeff lab` "
             f"journal ({payload['memories']} synthetic memories, {payload['projects']} projects, {payload['queries']} "
             "questions). Tokens are estimated as characters / 4; exact counts depend on each model's tokenizer.", "",
             "| What | When it is paid | Mean ≈ tokens | p95 | Max |", "| --- | --- | --- | --- | --- |"]
    for name, s in rows.items():
        lines.append(f"| {name} | {'per session' if 'Session' in name else 'per request' if 'per request' in name or 'always' in name else 'per call'} "
                     f"| {s['mean']} | {s['p95']} | {s['max']} |")
    lines += ["", "JEFF only adds context when a session starts (if the hook is installed) or when an agent asks it "
              "something. It never replays transcripts; memories are short notes you approved.", ""]
    mpath = jpath.with_suffix(".md")
    mpath.write_text("\n".join(lines), encoding="utf-8", newline="\n")
    return mpath
