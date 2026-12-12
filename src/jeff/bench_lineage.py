"""`jeff bench lineage`: does JEFF stop an agent from reopening a decision the owner already replaced?

Measured at retrieval level on a synthetic, hand-written case set (evaluations/cases/lineage_v1.json):
- Questions that revisit an old option: is the *current* decision shown, and is the change named explicitly?
- Control questions with no history: how often does JEFF wrongly say "you changed your mind"?
- New memories that return to an old option: does the save preview warn, naming the current decision?
- Refinements of the current decision and unrelated memories: how often does the preview warn wrongly?
Compared with no memory and with JEFF's plain keyword recall as it was before lineage. This measures what the
agent is shown, not what a model then does with it.
"""

from __future__ import annotations

import contextlib
import json
import os
import tempfile
import time
from pathlib import Path

from . import mcp


@contextlib.contextmanager
def temp_jeff():
    keys = ("JEFF_HOME", "JEFF_JOURNAL", "GIT_AUTHOR_NAME", "GIT_AUTHOR_EMAIL", "GIT_COMMITTER_NAME", "GIT_COMMITTER_EMAIL")
    saved = {k: os.environ.get(k) for k in keys}
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
        root = Path(tmp)
        os.environ.update({"JEFF_HOME": str(root / "home"), "JEFF_JOURNAL": str(root / "journal"),
                           "GIT_AUTHOR_NAME": "jeff-bench", "GIT_COMMITTER_NAME": "jeff-bench",
                           "GIT_AUTHOR_EMAIL": "bench@example.invalid", "GIT_COMMITTER_EMAIL": "bench@example.invalid"})
        try:
            mcp.run_cli(["init"])
            yield root
        finally:
            for k, v in saved.items():
                if v is None:
                    os.environ.pop(k, None)
                else:
                    os.environ[k] = v


def _cli(argv: list[str]) -> dict:
    code, out, err = mcp.run_cli(argv + ["--json"])
    if code != 0:
        raise RuntimeError(f"jeff {' '.join(argv)} failed: {out or err}")
    return json.loads(out)


def _project(project: str | None) -> list[str]:
    return ["--project", project] if project else []


def _save(root: Path, source: str, item: dict, project: str | None) -> str:
    f = root / "payload.json"
    f.write_text(json.dumps({"source": source, "notes": [item]}), encoding="utf-8")
    r = _cli(["log", "--file", str(f), "--apply"] + _project(project))
    if not r["added"]:
        raise RuntimeError(f"could not save {item['title']}: {r}")
    return r["added"][0]["id"]


def build(cases: dict, root: Path) -> dict[str, str]:
    """Save every chain in order (each version superseding the previous) and the unrelated memories.
    Returns chain key -> id of its current (last) version."""
    heads = {}
    for chain in cases["chains"]:
        prev = None
        for v in chain["versions"]:
            item = {"type": "decision", "title": v["title"], "body": v["body"],
                    "scope": "project" if chain["project"] else "global"}
            if prev:
                item["supersedes"] = prev
            prev = _save(root, v["source"], item, chain["project"])
        heads[chain["key"]] = prev
    for m in cases["memories"]:
        _save(root, "claude-code", {"type": "fact", "title": m["title"], "body": m["body"],
                                    "scope": "project" if m["project"] else "global"}, m["project"])
    return heads


def _probe(cases: dict, heads: dict, root: Path) -> tuple[list[dict], list[dict]]:
    recall_rows = []
    for p in cases["recall_probes"]:
        r = _cli(["recall", p["q"]] + _project(p["project"]))
        shown = [h["id"] for h in r["results"]]
        named = [c["current"] for c in r["changed"]]
        recall_rows.append({"probe": p, "head": heads.get(p["chain"]), "shown": shown, "named": named})
    draft_rows = []
    for p in cases["draft_probes"]:
        item = {"type": "decision", "title": p["title"], "body": p["body"],
                "scope": "project" if p["project"] else "global"}
        f = root / "draft.json"
        f.write_text(json.dumps({"source": "bench", "notes": [item]}), encoding="utf-8")
        r = _cli(["log", "--file", str(f)] + _project(p["project"]))  # preview only
        draft_rows.append({"probe": p, "head": heads.get(p["chain"]), "warnings": r["warnings"]})
    return recall_rows, draft_rows


def _rate(rows, ok):
    return round(sum(1 for r in rows if ok(r)) / len(rows), 3) if rows else None


def _named(r):
    return r["head"] in r["named"]


def _lineage_warned(r):
    return any("return to" in w and r["head"] in w for w in r["warnings"])


def _any_lineage_warning(r):
    return any("return to" in w for w in r["warnings"])


def _score(recall_rows, draft_rows) -> dict:
    revisit = [r for r in recall_rows if r["probe"]["chain"]]
    control = [r for r in recall_rows if not r["probe"]["chain"]]
    returns = [r for r in draft_rows if r["probe"]["kind"] == "return"]
    others = [r for r in draft_rows if r["probe"]["kind"] != "return"]
    out = {"current decision shown": _rate(revisit, lambda r: r["head"] in r["shown"] or _named(r)),
           "change named": _rate(revisit, _named), "recall false alarms": _rate(control, lambda r: bool(r["named"])),
           "returns caught": _rate(returns, _lineage_warned), "draft false alarms": _rate(others, _any_lineage_warning)}
    for w in ("named", "paraphrased"):
        rv = [r for r in revisit if r["probe"].get("wording") == w]
        rt = [r for r in returns if r["probe"].get("wording") == w]
        if rv or rt:
            out[f"change named ({w})"] = _rate(rv, _named)
            out[f"returns caught ({w})"] = _rate(rt, _lineage_warned)
    return out


def _with_env(env: dict, fn):
    saved = {k: os.environ.get(k) for k in env}
    os.environ.update({k: v for k, v in env.items() if v is not None})
    for k, v in env.items():
        if v is None:
            os.environ.pop(k, None)
    try:
        return fn()
    finally:
        for k, v in saved.items():
            if v is None:
                os.environ.pop(k, None)
            else:
                os.environ[k] = v


def tune_meaning(case_files: list[Path], grid: list[tuple[float, float]], model_home: Path, log=print) -> list[dict]:
    """Score each (SEM_MIN, SEM_MARGIN) on the given (development) case sets. Each journal is built once."""
    rows = {g: [] for g in grid}
    for cf in case_files:
        cases = json.loads(cf.read_text(encoding="utf-8"))
        with temp_jeff() as root:
            heads = build(cases, root)
            for g in grid:
                env = {"JEFF_MODEL_HOME": str(model_home), "JEFF_LINEAGE_MEANING": f"{g[0]},{g[1]}"}
                rows[g].append(_score(*_with_env(env, lambda: _probe(cases, heads, root))))
        log(f"  tuned on {cases['name']}")
    out = []
    for g, ms in rows.items():
        avg = {k: round(sum(m[k] for m in ms) / len(ms), 3) for k in ("change named", "recall false alarms",
                                                                         "returns caught", "draft false alarms")}
        out.append({"min": g[0], "margin": g[1], **avg})
    return out


def run_lineage(cases_file: Path, out_dir: Path, log=print, model_home: Path | None = None) -> Path:
    """Words-only lineage always; lineage with meaning too when `model_home` holds the embedding model."""
    cases = json.loads(cases_file.read_text(encoding="utf-8"))
    t0 = time.perf_counter()
    passes = {"words": {"JEFF_NO_SEMANTIC": "1"}}
    if model_home is not None:
        passes["meaning"] = {"JEFF_MODEL_HOME": str(model_home), "JEFF_NO_SEMANTIC": None}
    results = {}
    with temp_jeff() as root:
        heads = build(cases, root)
        log(f"  journal: {len(cases['chains'])} decision histories, {len(cases['memories'])} other memories")
        for name, env in passes.items():
            results[name] = _with_env(env, lambda: _probe(cases, heads, root))
            log(f"  probed: {name}")
    recall_rows, draft_rows = results["words"]
    revisit = [r for r in recall_rows if r["probe"]["chain"]]
    control = [r for r in recall_rows if not r["probe"]["chain"]]
    returns = [r for r in draft_rows if r["probe"]["kind"] == "return"]
    others = [r for r in draft_rows if r["probe"]["kind"] != "return"]

    def same_title_warned(r):
        return any("same title" in w and r["head"] and r["head"] in w for w in r["warnings"])

    recall_results = {
        "no memory": {"current decision shown": 0.0, "change named": 0.0, "false alarms": 0.0},
        "keyword recall, before lineage": {
            "current decision shown": _rate(revisit, lambda r: r["head"] in r["shown"]),
            "change named": 0.0, "false alarms": 0.0}}
    draft_results = {"before lineage (same-title warning only)": {
        "returns caught": _rate(returns, same_title_warned), "false alarms": 0.0}}
    labels = {"words": "JEFF with lineage", "meaning": "JEFF with lineage + meaning"}
    by_wording = {}
    misses = {}
    for name, (rr, dr) in results.items():
        s = _score(rr, dr)
        recall_results[labels[name]] = {"current decision shown": s["current decision shown"],
                                        "change named": s["change named"], "false alarms": s["recall false alarms"]}
        draft_results[labels[name]] = {"returns caught": s["returns caught"], "false alarms": s["draft false alarms"]}
        by_wording[labels[name]] = {k: v for k, v in s.items() if "(" in k}
        rv = [r for r in rr if r["probe"]["chain"]]
        ct = [r for r in rr if not r["probe"]["chain"]]
        rt = [r for r in dr if r["probe"]["kind"] == "return"]
        ot = [r for r in dr if r["probe"]["kind"] != "return"]
        sfx = "" if name == "words" else f" ({name})"
        misses.update({
            f"recall{sfx}": [r["probe"]["q"] for r in rv if r["head"] not in r["shown"] and not _named(r)],
            f"recall false alarms{sfx}": [r["probe"]["q"] for r in ct if r["named"]],
            f"drafts{sfx}": [r["probe"]["title"] for r in rt if not _lineage_warned(r)],
            f"draft false alarms{sfx}": [r["probe"]["title"] for r in ot if _any_lineage_warning(r)]})
    from .lineage import meaning_settings

    lo, margin = meaning_settings()
    stamp = time.strftime("%Y-%m-%d")
    payload = {"case_set": cases["name"], "about": cases.get("about", ""), "date": stamp, "minutes": round((time.perf_counter() - t0) / 60, 1),
               "counts": {"revisit questions": len(revisit), "control questions": len(control),
                          "returning drafts": len(returns), "other drafts": len(others)},
               "recall": recall_results, "drafts": draft_results, "by_wording": by_wording,
               "meaning_settings": {"min": lo, "margin": margin} if model_home is not None else None,
               "misses": misses}
    out_dir.mkdir(parents=True, exist_ok=True)
    jpath = out_dir / f"{cases['name']}-{stamp}.json"
    jpath.write_text(json.dumps(payload, indent=1), encoding="utf-8")
    mpath = jpath.with_suffix(".md")
    mpath.write_text(render(payload), encoding="utf-8", newline="\n")
    return mpath


def render(p: dict) -> str:
    c = p["counts"]
    lines = [f"# Decision lineage benchmark: {p['case_set']} ({p['date']})", "",
             "Generated by `jeff bench lineage`. Synthetic, hand-written cases (written before the first run, not tuned "
             "afterwards). Measures what an agent is shown, not what a model then does with it.", "",
             f"## Questions that revisit a replaced option ({c['revisit questions']}) and controls ({c['control questions']})",
             "", "| Setup | Current decision shown | Change named explicitly | False alarms on controls |",
             "| --- | --- | --- | --- |"]
    for name, m in p["recall"].items():
        lines.append(f"| {name} | {m['current decision shown']} | {m['change named']} | {m['false alarms']} |")
    lines += ["", f"## New memories that return to a replaced option ({c['returning drafts']}) and others "
              f"({c['other drafts']}: refinements and unrelated)", "",
              "| Setup | Returns caught in the save preview | False alarms |", "| --- | --- | --- |"]
    for name, m in p["drafts"].items():
        lines.append(f"| {name} | {m['returns caught']} | {m['false alarms']} |")
    if any(p.get("by_wording", {}).values()):
        keys = sorted({k for v in p["by_wording"].values() for k in v})
        lines += ["", "## By wording: probes that name the old option vs describe it without naming it", "",
                  "| Setup | " + " | ".join(keys) + " |", "| --- |" + " --- |" * len(keys)]
        for name, m in p["by_wording"].items():
            lines.append(f"| {name} | " + " | ".join(str(m.get(k)) for k in keys) + " |")
    if p.get("meaning_settings"):
        ms = p["meaning_settings"]
        lines += ["", f"Meaning settings (chosen on lineage_v1-v3 only): similarity >= {ms['min']}, "
                  f"closer to the old option than to the current one by >= {ms['margin']}. "
                  "Model: bge-small-en-v1.5 (INT8, local)."]
    lines += ["", "## Misses, listed", ""]
    for k, v in p["misses"].items():
        lines.append(f"- {k}: " + ("; ".join(f"`{x}`" for x in v) if v else "none"))
    lines += ["", "## How to read this", "",
              "- *Current decision shown*: the agent sees the decision that replaced the option it asked about.",
              "- *Change named explicitly*: JEFF also says the option was replaced, when, and why.",
              f"- About this set: {p.get('about') or 'hand-written synthetic cases'}",
              "- The set is small; treat it as a regression check, not proof.", ""]
    return "\n".join(lines)
