"""Cross-agent parity: a memory saved from one agent is recalled identically from any other agent, whether it
calls the CLI (Claude Code / Codex skills), the MCP server (any MCP client), or runs in a sandbox that cannot
write JEFF's cache."""

from __future__ import annotations

import io
import json
import subprocess

import pytest

from jeff import cli, config, mcp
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
    (proj / "src" / "deep").mkdir(parents=True)
    subprocess.run(["git", "init", "-q", "-b", "main", str(proj)], check=True)
    monkeypatch.chdir(proj)
    assert cli.main(["init"]) == 0
    return tmp_path


NOTES = [
    {"type": "decision", "title": "Use SQLite for the Atlas cache", "body": "One file, no server to run.",
     "tags": ["database"], "scope": "project"},
    {"type": "preference", "title": "Short commit messages", "body": "type/short description.", "scope": "global"},
    {"type": "lesson", "title": "USB hub drops camera frames", "body": "Plug the camera straight in.", "scope": "global"},
]
QUESTIONS = ["what did we pick for the database?", "camera frames dropping", "commit message style", "banana bread"]


def save_from(env, source: str, notes=NOTES) -> dict:
    f = env / f"{source}.json"
    f.write_text(json.dumps({"source": source, "notes": notes}), encoding="utf-8")
    return cli_json(["log", "--file", str(f), "--apply"])


def cli_json(argv: list[str]) -> dict:
    code, out, _ = mcp.run_cli(argv + ["--json"])
    assert code == 0, out
    return json.loads(out)


def mcp_call(name: str, arguments: dict) -> tuple[dict | str, bool]:
    reply = mcp.handle({"jsonrpc": "2.0", "id": 1, "method": "tools/call",
                        "params": {"name": name, "arguments": arguments}})
    res = reply["result"]
    text = res["content"][0]["text"]
    try:
        return json.loads(text), res["isError"]
    except json.JSONDecodeError:
        return text, res["isError"]


def test_saved_in_claude_recalled_identically_everywhere(env, monkeypatch):
    save_from(env, "claude-code")
    for q in QUESTIONS:
        root = cli_json(["recall", q])
        monkeypatch.chdir(env / "atlas" / "src" / "deep")   # another agent opened in a subfolder
        deep = cli_json(["recall", q])
        over_mcp, err = mcp_call("jeff_recall", {"query": q})
        monkeypatch.chdir(env / "atlas")
        assert not err
        assert root == deep == over_mcp, q
    assert cli_json(["recall", "banana bread"])["abstained"] is True
    hit = cli_json(["recall", "what did we pick for the database?"])["results"][0]
    assert hit["title"] == "Use SQLite for the Atlas cache"


def test_same_memory_from_another_agent_is_a_duplicate(env):
    save_from(env, "claude-code")
    r = save_from(env, "codex")
    assert r["added"] == [] and len(r["duplicates"]) == len(NOTES)


def test_recall_is_identical_when_the_cache_cannot_be_written(env, monkeypatch):
    save_from(env, "claude-code")
    normal = [cli_json(["recall", q]) for q in QUESTIONS]
    # Simulate a sandboxed agent: a fresh JEFF_HOME whose cache folder cannot be created.
    sandbox = env / "sandbox-home"
    sandbox.mkdir()
    (sandbox / "cache").write_text("not a folder", encoding="utf-8")
    cfg_src = config.load().config_file
    monkeypatch.setenv("JEFF_HOME", str(sandbox))
    if cfg_src.exists():
        (sandbox / cfg_src.name).write_bytes(cfg_src.read_bytes())
    sandboxed = [cli_json(["recall", q]) for q in QUESTIONS]
    assert sandboxed == normal


def test_mcp_log_previews_and_needs_the_matching_approval(env):
    args = {"notes": NOTES[:1], "source": "cursor"}
    preview, err = mcp_call("jeff_log", args)
    assert not err and preview["mode"] == "preview" and Journal(config.load()).load_notes() == []
    code = preview["approval"]
    wrong, err = mcp_call("jeff_log", {**args, "approval": "000000000000"})
    assert err and "does not match" in wrong
    changed, err = mcp_call("jeff_log", {**args, "notes": NOTES[1:2], "approval": code})
    assert err  # notes changed after the user saw the preview
    assert Journal(config.load()).load_notes() == []
    saved, err = mcp_call("jeff_log", {**args, "approval": code})
    assert not err and len(saved["added"]) == 1
    note = Journal(config.load()).load_notes()[0]
    assert note.source == "cursor" and note.title == NOTES[0]["title"]


def test_mcp_protocol_over_stdio(env):
    msgs = [
        {"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {"protocolVersion": "2025-06-18"}},
        {"jsonrpc": "2.0", "method": "notifications/initialized"},
        {"jsonrpc": "2.0", "id": 2, "method": "tools/list"},
        {"jsonrpc": "2.0", "id": 3, "method": "tools/call", "params": {"name": "jeff_status", "arguments": {}}},
        {"jsonrpc": "2.0", "id": 4, "method": "nope"},
    ]
    stdin = io.StringIO("\n".join(json.dumps(m) for m in msgs) + "\nnot json\n")
    stdout = io.StringIO()
    assert mcp.serve(stdin, stdout) == 0
    replies = [json.loads(line) for line in stdout.getvalue().splitlines()]
    assert [r["id"] for r in replies] == [1, 2, 3, 4, None]  # the notification gets no reply
    assert replies[0]["result"]["serverInfo"]["name"] == "jeff"
    names = {t["name"] for t in replies[1]["result"]["tools"]}
    assert names == {"jeff_recall", "jeff_sniff", "jeff_why", "jeff_get", "jeff_log", "jeff_status"}
    assert replies[2]["result"]["isError"] is False
    assert replies[3]["error"]["code"] == -32601 and replies[4]["error"]["code"] == -32700


def test_install_hook_for_codex(env, monkeypatch):
    home = env / "fakehome"
    monkeypatch.setenv("HOME", str(home))
    monkeypatch.setenv("USERPROFILE", str(home))
    assert cli.main(["install-hook", "--codex", "--apply"]) == 0
    data = json.loads((home / ".codex" / "hooks.json").read_text(encoding="utf-8"))
    assert data["hooks"]["SessionStart"][0]["hooks"][0]["command"] == "jeff sniff --hook"
    assert not (home / ".claude").exists()


def test_install_mcp_previews_then_writes_and_removes(tmp_path, capsys):
    cfg = tmp_path / "mcp.json"
    cfg.write_text(json.dumps({"mcpServers": {"other": {"command": "x"}}, "theme": "dark"}), encoding="utf-8")
    assert cli.main(["install-mcp", "--config", str(cfg)]) == 0
    assert "jeff" not in json.loads(cfg.read_text(encoding="utf-8"))["mcpServers"]  # preview changes nothing
    assert cli.main(["install-mcp", "--config", str(cfg), "--apply"]) == 0
    data = json.loads(cfg.read_text(encoding="utf-8"))
    assert data["mcpServers"]["jeff"]["args"] == ["mcp"] and data["mcpServers"]["other"] and data["theme"] == "dark"
    assert (tmp_path / "mcp.json.jeff-backup").exists()
    assert cli.main(["install-mcp", "--config", str(cfg), "--remove", "--apply"]) == 0
    assert json.loads(cfg.read_text(encoding="utf-8")) == {"mcpServers": {"other": {"command": "x"}}, "theme": "dark"}


def test_install_mcp_refuses_broken_json(tmp_path):
    cfg = tmp_path / "settings.json"
    cfg.write_text("{oops", encoding="utf-8")
    assert cli.main(["install-mcp", "--config", str(cfg), "--apply"]) != 0
    assert cfg.read_text(encoding="utf-8") == "{oops"
