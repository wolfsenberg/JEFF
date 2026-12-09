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
    with tempfile.TemporaryDirectory() as tmp:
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


def run_lineage(cases_file: Path, out_dir: Path, log=print) -> Path:
    cases = json.loads(cases_file.read_text(encoding="utf-8"))
    t0 = time.perf_counter()
    with temp_jeff() as root:
        heads = build(cases, root)
        log(f"  journal: {len(cases['chains'])} decision histories, {len(cases['memories'])} other memories")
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

    revisit = [r for r in recall_rows if r["probe"]["chain"]]
    control = [r for r in recall_rows if not r["probe"]["chain"]]

    def rate(rows, ok):
        return round(sum(1 for r in rows if ok(r)) / len(rows), 3) if rows else None

    recall_results = {
        "no memory": {"current decision shown": 0.0, "change named": 0.0, "false alarms": 0.0},
        "keyword recall, before lineage": {
            "current decision shown": rate(revisit, lambda r: r["head"] in r["shown"]),
            "change named": 0.0, "false alarms": 0.0},
        "JEFF with lineage": {
            "current decision shown": rate(revisit, lambda r: r["head"] in r["shown"] or r["head"] in r["named"]),
            "change named": rate(revisit, lambda r: r["head"] in r["named"]),
            "false alarms": rate(control, lambda r: bool(r["named"]))},
    }
    returns = [r for r in draft_rows if r["probe"]["kind"] == "return"]
    others = [r for r in draft_rows if r["probe"]["kind"] != "return"]

    def lineage_warned(r):
        return any("return to" in w and r["head"] in w for w in r["warnings"])

    def any_lineage_warning(r):
        return any("return to" in w for w in r["warnings"])

    def same_title_warned(r):
        return any("same title" in w and r["head"] and r["head"] in w for w in r["warnings"])

    draft_results = {
        "before lineage (same-title warning only)": {
            "returns caught": rate(returns, same_title_warned), "false alarms": 0.0},
        "JEFF with lineage": {
            "returns caught": rate(returns, lineage_warned),
            "false alarms": rate(others, any_lineage_warning)},
    }
    misses = {
        "recall": [r["probe"]["q"] for r in revisit if r["head"] not in r["shown"] and r["head"] not in r["named"]],
        "recall false alarms": [r["probe"]["q"] for r in control if r["named"]],
        "drafts": [r["probe"]["title"] for r in returns if not lineage_warned(r)],
        "draft false alarms": [r["probe"]["title"] for r in others if any_lineage_warning(r)],
    }
    stamp = time.strftime("%Y-%m-%d")
    payload = {"case_set": cases["name"], "date": stamp, "minutes": round((time.perf_counter() - t0) / 60, 1),
               "counts": {"revisit questions": len(revisit), "control questions": len(control),
                          "returning drafts": len(returns), "other drafts": len(others)},
               "recall": recall_results, "drafts": draft_results, "misses": misses}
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
    lines += ["", "## Misses, listed", ""]
    for k, v in p["misses"].items():
        lines.append(f"- {k}: " + ("; ".join(f"`{x}`" for x in v) if v else "none"))
    lines += ["", "## How to read this", "",
              "- *Current decision shown*: the agent sees the decision that replaced the option it asked about.",
              "- *Change named explicitly*: JEFF also says the option was replaced, when, and why.",
              "- The set is small and written by JEFF's authors; treat it as a regression check, not proof.", ""]
    return "\n".join(lines)
