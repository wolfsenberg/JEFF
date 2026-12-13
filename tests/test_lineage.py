"""Decision lineage: changes of mind are linked, traced by `jeff why`, and guard against reopening decisions."""

from __future__ import annotations

import json
import subprocess

import pytest

from jeff import cli, config, mcp
from jeff import notes as N
from jeff.journal import Journal


@pytest.fixture
def env(tmp_path, monkeypatch):
    monkeypatch.setenv("JEFF_HOME", str(tmp_path / "home"))
    monkeypatch.setenv("JEFF_JOURNAL", str(tmp_path / "journal"))
    for k in ("GIT_AUTHOR_NAME", "GIT_COMMITTER_NAME"):
        monkeypatch.setenv(k, "Test")
    for k in ("GIT_AUTHOR_EMAIL", "GIT_COMMITTER_EMAIL"):
        monkeypatch.setenv(k, "test@example.invalid")
    proj = tmp_path / "atlas"
    proj.mkdir()
    subprocess.run(["git", "init", "-q", "-b", "main", str(proj)], check=True)
    monkeypatch.chdir(proj)
    assert cli.main(["init"]) == 0
    return tmp_path


def run(argv):
    code, out, _ = mcp.run_cli(argv + ["--json"])
    assert code == 0, out
    return json.loads(out)


def save(source, title, body, supersedes=None, scope="project"):
    item = {"type": "decision", "title": title, "body": body, "scope": scope}
    if supersedes:
        item["supersedes"] = supersedes
    f = config.load().home / f"{abs(hash(title))}.json"
    f.parent.mkdir(parents=True, exist_ok=True)
    f.write_text(json.dumps({"source": source, "notes": [item]}), encoding="utf-8")
    r = run(["log", "--file", str(f), "--apply"])
    return r["added"][0]["id"]


@pytest.fixture
def history(env):
    """SQLite (Claude) -> Postgres (Codex) -> Postgres with read replicas (Cursor)."""
    a = save("claude-code", "Use SQLite for the Atlas cache", "One file, no server to run.")
    b = save("codex", "Use Postgres for the Atlas cache", "We need row-level security for tenants now.", supersedes=a)
    c = save("cursor", "Use Postgres with read replicas for the Atlas cache", "Read traffic tripled.", supersedes=b)
    return a, b, c


def test_link_is_stored_in_the_memory_and_old_notes_still_parse(history):
    a, b, c = history
    j = Journal(config.load())
    assert j.get(b).supersedes == a and j.get(c).supersedes == b and j.get(a).supersedes == ""
    assert "supersedes" not in N.render(j.get(a))  # memories without a link look exactly as before
    assert [j.get(x).status for x in (a, b, c)] == ["superseded", "superseded", "active"]


def test_why_traces_the_whole_chain_newest_first(history):
    a, b, c = history
    r = run(["why", "atlas cache database"])
    (chain,) = r["chains"]
    assert [n["id"] for n in chain] == [c, b, a]
    assert [n["source"] for n in chain] == ["cursor", "codex", "claude-code"]
    assert chain[1]["body"].startswith("We need row-level security")
    # the same chain is found whichever version the question matches best
    assert [n["id"] for n in run(["why", "sqlite"])["chains"][0]] == [c, b, a]
    code, out, _ = mcp.run_cli(["why", "sqlite"])
    assert "replaced: Use SQLite for the Atlas cache" in out and "current" in out


def test_why_over_mcp_matches_the_cli(history):
    reply = mcp.handle({"jsonrpc": "2.0", "id": 1, "method": "tools/call",
                        "params": {"name": "jeff_why", "arguments": {"query": "sqlite"}}})
    assert json.loads(reply["result"]["content"][0]["text"]) == run(["why", "sqlite"])


def test_recall_warns_when_the_question_is_about_a_replaced_option(history):
    a, b, c = history
    r = run(["recall", "sqlite"])
    assert r["abstained"] is True  # no active memory mentions SQLite ...
    assert r["changed"] and r["changed"][0]["current"] == c  # ... but JEFF says it was replaced, and by what
    r = run(["recall", "should we use sqlite?"])
    assert r["changed"][0]["current"] == c
    code, out, _ = mcp.run_cli(["recall", "should we use sqlite?"])
    assert "changed your mind" in out and "Use Postgres with read replicas" in out


def test_recall_without_history_has_no_change_notes(env):
    save("claude-code", "Use Redis for sessions", "Fast and simple.")
    assert run(["recall", "redis sessions"])["changed"] == []


def test_log_preview_warns_before_returning_to_an_old_option(history):
    a, b, c = history
    back = run(["log", "--type", "decision", "--title", "Switch the Atlas cache back to SQLite",
                "--body", "SQLite is simpler.", "--scope", "project"])
    assert any("looks like a return to" in w and c in w for w in back["warnings"])
    refine = run(["log", "--type", "decision", "--title", "Use Postgres read replicas in two regions for Atlas",
                  "--body", "Read traffic tripled again; add a second region.", "--scope", "project"])
    assert not any("return to" in w for w in refine["warnings"])
    other = run(["log", "--type", "decision", "--title", "Use Redis for sessions", "--body", "Fast.",
                 "--scope", "project"])
    assert not any("return to" in w for w in other["warnings"])
    deliberate = run(["log", "--type", "decision", "--title", "Switch the Atlas cache back to SQLite",
                      "--body", "Tenants moved out; simpler again.", "--scope", "project", "--supersedes", c])
    assert not any("return to" in w for w in deliberate["warnings"])


def test_everyday_word_from_an_old_title_is_not_a_return(history):
    """'run' is left behind from the SQLite note ("no server to run"), but a note about running tests is not a
    return to SQLite: naming must come with topic overlap."""
    a, b, c = history
    other = run(["log", "--type", "lesson", "--title", "Run the Atlas test suite in parallel",
                 "--body", "pytest -n auto halves the wait.", "--scope", "project"])
    assert not any("return to" in w for w in other["warnings"])


def test_session_start_lists_recent_changes_of_mind(history):
    a, b, c = history
    code, out, _ = mcp.run_cli(["sniff", "--hook"])
    assert "changed your mind" in out and c in out
    assert run(["sniff"])["changed"][0]["current"] == c


def test_lineage_benchmark_runs_on_a_tiny_case_set(tmp_path):
    from jeff.bench_lineage import run_lineage

    cases = {
        "name": "tiny", "about": "test",
        "chains": [{"key": "db", "project": "app", "versions": [
            {"title": "Use SQLite for the app", "body": "Simple.", "source": "codex"},
            {"title": "Use Postgres for the app", "body": "Need concurrency.", "source": "claude-code"}]}],
        "memories": [{"project": "app", "title": "App logs go to Loki", "body": "Grafana."}],
        "recall_probes": [{"q": "go back to sqlite?", "project": "app", "chain": "db"},
                          {"q": "where do app logs go?", "project": "app", "chain": None}],
        "draft_probes": [{"kind": "return", "chain": "db", "project": "app", "title": "Move the app back to SQLite",
                          "body": "Simpler."},
                         {"kind": "unrelated", "chain": None, "project": "app", "title": "Use Plausible analytics",
                          "body": "Cheap."}],
    }
    f = tmp_path / "tiny.json"
    f.write_text(json.dumps(cases), encoding="utf-8")
    report = run_lineage(f, tmp_path / "out", log=lambda *_: None)
    data = json.loads(report.with_suffix(".json").read_text(encoding="utf-8"))
    assert data["recall"]["JEFF with lineage"]["change named"] == 1.0
    assert data["recall"]["JEFF with lineage"]["false alarms"] == 0.0
    assert data["drafts"]["JEFF with lineage"]["returns caught"] == 1.0
    assert "Decision lineage benchmark" in report.read_text(encoding="utf-8")
