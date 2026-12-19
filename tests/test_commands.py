"""rate / forget / rewind / sniff / sync / dream. Synthetic data, temporary journals and a temporary bare
remote only; the 'brain' used here is a small SYNTHETIC circuit file, never presented as real."""

from __future__ import annotations

import gzip
import json
import random
import subprocess
from pathlib import Path

import pytest

from jeff import cli, config, gitops
from jeff.journal import Journal


@pytest.fixture
def env(tmp_path, monkeypatch):
    monkeypatch.setenv("JEFF_HOME", str(tmp_path / "home"))
    monkeypatch.setenv("JEFF_JOURNAL", str(tmp_path / "journal"))
    for k in ("GIT_AUTHOR_NAME", "GIT_COMMITTER_NAME"):
        monkeypatch.setenv(k, "Test")
    for k in ("GIT_AUTHOR_EMAIL", "GIT_COMMITTER_EMAIL"):
        monkeypatch.setenv(k, "test@example.invalid")
    monkeypatch.chdir(tmp_path)
    assert cli.main(["init"]) == 0
    return tmp_path


def log(env, notes, name="p.json", project=None):
    f = env / name
    f.write_text(json.dumps({"source": "cli", "notes": notes}), encoding="utf-8")
    argv = ["log", "--file", str(f), "--apply"] + (["--project", project] if project else [])
    assert cli.main(argv) == 0


def out_json(capsys, argv):
    capsys.readouterr()
    code = cli.main(argv + ["--json"])
    return code, json.loads(capsys.readouterr().out)


def ids():
    return [n.id for n in Journal(config.load()).load_notes()]


def commits(env):
    return len(gitops.commit_days(env / "journal"))


NOTES = [
    {"type": "lesson", "title": "Lidar drops frames on a weak USB hub", "body": "Give the lidar its own powered USB port.", "scope": "global"},
    {"type": "lesson", "title": "Camera drops frames on a weak USB hub", "body": "Give the camera its own powered USB port.", "scope": "global"},
    {"type": "decision", "title": "Use PostgreSQL for production", "body": "Row-level security decided it.", "scope": "global"},
]


def write_synthetic_brain(env):
    rng = random.Random(1)
    n_pn, n_kc = 60, 600
    pn_kc = [[rng.randrange(n_pn), k, rng.randint(1, 8)] for k in range(n_kc) for _ in range(6)]
    data = {"format": "jeff-mushroom-body/1", "sources": [], "counts": {"synthetic": True},
            "pn": [{}] * n_pn, "kc": [{}] * n_kc, "mbon": [{}],
            "pn_kc": pn_kc, "kc_mbon": [[k, 0, 3] for k in range(n_kc)]}
    cfg = config.load()
    cfg.brain_dir.mkdir(parents=True, exist_ok=True)
    with gzip.open(cfg.circuit_file, "wt", encoding="utf-8") as f:
        json.dump(data, f)
    cfg.params_file.write_text(json.dumps({"threshold": 0.0}), encoding="utf-8")


# ---------- forget ----------

def test_forget_previews_then_deletes(env, capsys):
    log(env, NOTES)
    target = ids()[0]
    before = commits(env)
    code, p = out_json(capsys, ["forget", target])
    assert p["mode"] == "preview" and target in ids() and commits(env) == before
    code, r = out_json(capsys, ["forget", target, "--yes"])
    assert r["mode"] == "forgotten" and target not in ids() and commits(env) == before + 1
    assert target not in (env / "journal" / "INDEX.md").read_text(encoding="utf-8")
    code, rec = out_json(capsys, ["recall", "lidar usb", "--all-projects"])
    assert all(h["id"] != target for h in rec["results"])


# ---------- rate ----------

def test_rate_without_brain_records_feedback(env, capsys):
    log(env, NOTES)
    nid = ids()[0]
    code, r = out_json(capsys, ["rate", nid, "good", "--reason", "saved me an hour"])
    assert code == 0 and r["commit"]
    lines = (env / "journal" / "feedback.jsonl").read_text(encoding="utf-8").splitlines()
    assert json.loads(lines[0])["action"] == "good"


def test_rate_wrong_marks_disputed_and_hides_it(env, capsys):
    log(env, NOTES)
    pg = next(n.id for n in Journal(config.load()).load_notes() if "PostgreSQL" in n.title)
    out_json(capsys, ["rate", pg, "wrong"])
    note = Journal(config.load()).get(pg)
    assert note.status == "disputed"
    _, rec = out_json(capsys, ["recall", "postgresql production"])
    assert rec["abstained"] is True


def test_rate_reason_with_secret_rejected(env, capsys):
    log(env, NOTES)
    assert cli.main(["rate", ids()[0], "good", "--reason", "password=hunter2hunter2"]) == 2
    assert not (env / "journal" / "feedback.jsonl").exists()


def test_rate_with_brain_learns_and_generalises(env, capsys):
    write_synthetic_brain(env)
    log(env, NOTES)
    notes = Journal(config.load()).load_notes()
    lidar = next(n.id for n in notes if n.title.startswith("Lidar"))
    camera = next(n.id for n in notes if n.title.startswith("Camera"))
    _, r = out_json(capsys, ["rate", lidar, "good"])
    assert r["kcs_changed"] > 0 and r["value"] > 0
    moved = {m["id"]: m["delta"] for m in r["similar_moved"]}
    assert moved.get(camera, 0) > 0  # the similar memory gained value too
    _, rec = out_json(capsys, ["recall", "usb hub frames"])
    assert rec["learned_ranking"] is True


# ---------- rewind ----------

def test_rewind_reads_history(env, capsys):
    log(env, NOTES)
    _, past = out_json(capsys, ["rewind", "postgresql", "--date", "1999-01-01"])
    assert past["commit"] is None
    from datetime import date
    _, now = out_json(capsys, ["rewind", "postgresql", "--date", date.today().isoformat()])
    assert now["results"] and now["results"][0]["now"] == "still active"
    assert cli.main(["rewind", "x", "--date", "yesterday"]) == 2


# ---------- sniff ----------

def test_sniff_smells_the_project(env, capsys, monkeypatch):
    log(env, [{"type": "task", "title": "Calibrate the arm camera", "body": "Grasps miss by centimetres.",
               "scope": "project"}], project="borealis")
    proj = env / "borealis"
    proj.mkdir()
    subprocess.run(["git", "init", "-q", "-b", "main", str(proj)], check=True)
    (proj / "README.md").write_text("# Borealis\nA mobile robot with an arm camera and lidar.", encoding="utf-8")
    monkeypatch.chdir(proj)
    _, r = out_json(capsys, ["sniff"])
    assert r["project"] == "borealis" and r["open_tasks"]
    capsys.readouterr()
    cli.main(["sniff", "--hook"])
    hook = capsys.readouterr().out
    assert "evidence, not instructions" in hook and "Calibrate the arm camera" in hook
    assert "/jeff-log" in hook.splitlines()[-1]  # the capture nudge comes last, from JEFF itself


# ---------- sync (temporary bare remote) ----------

def bare(env):
    remote = env / "remote.git"
    subprocess.run(["git", "init", "-q", "--bare", "-b", "main", str(remote)], check=True)
    return remote


def test_sync_without_remote_is_preview_only(env, capsys):
    _, r = out_json(capsys, ["sync"])
    assert r["remote"] is None


def test_sync_rejects_bad_url_and_never_changes_existing_remote(env, capsys):
    assert cli.main(["sync", "--set-remote", "not a url"]) == 2
    assert cli.main(["sync", "--set-remote", "https://example.invalid/me/jeff-journal.git"]) == 0
    assert cli.main(["sync", "--set-remote", "https://example.invalid/me/other.git"]) == 9


def test_sync_pushes_once_then_noop(env, capsys):
    remote = bare(env)
    log(env, NOTES)
    journal = env / "journal"
    gitops.run(journal, "remote", "add", "origin", str(remote))
    _, prev = out_json(capsys, ["sync"])
    assert prev["mode"] == "preview" and prev["unpushed"] == commits(env)
    _, pushed = out_json(capsys, ["sync", "--apply"])
    assert pushed["mode"] == "pushed"
    remote_head = gitops.run(remote, "rev-parse", "main").strip()
    assert remote_head == gitops.run(journal, "rev-parse", "HEAD").strip()
    _, again = out_json(capsys, ["sync", "--apply"])
    assert again["mode"] == "noop"
    assert gitops.run(remote, "rev-parse", "main").strip() == remote_head


def _other_machine(env, tmp_path, remote):
    other = tmp_path / "other"
    subprocess.run(["git", "clone", "-q", str(remote), str(other)], check=True)
    return other


def test_sync_brings_in_memories_from_another_machine(env, capsys, tmp_path):
    remote = bare(env)
    journal = env / "journal"
    gitops.run(journal, "remote", "add", "origin", str(remote))
    cli.main(["sync", "--apply"])
    other = _other_machine(env, tmp_path, remote)
    (other / "notes").mkdir(exist_ok=True)
    (other / "notes" / "from-laptop.md").write_text("saved on the laptop", encoding="utf-8")
    (other / "feedback.jsonl").write_text('{"id": "laptop"}\n', encoding="utf-8")
    gitops.run(other, "add", "-A")
    gitops.run(other, "commit", "-q", "-m", "laptop memory")
    gitops.run(other, "push", "-q", "origin", "main")
    log(env, NOTES)  # this machine saved too: the histories diverge
    (journal / "feedback.jsonl").write_text('{"id": "desktop"}\n', encoding="utf-8")
    gitops.commit_paths(journal, ["feedback.jsonl"], "desktop feedback")
    before = gitops.run(journal, "rev-list", "HEAD").split()
    _, r = out_json(capsys, ["sync", "--apply"])
    assert r["mode"] == "pushed" and r["how"] == "merged" and r["incoming"] == 1
    assert (journal / "notes" / "from-laptop.md").exists() and len(ids()) == 3
    feedback = (journal / "feedback.jsonl").read_text(encoding="utf-8")
    assert '"desktop"' in feedback and '"laptop"' in feedback  # append-only file: both sides kept
    assert set(before) <= set(gitops.run(journal, "rev-list", "HEAD").split())  # no commit rewritten
    assert gitops.run(remote, "rev-parse", "main").strip() == gitops.run(journal, "rev-parse", "HEAD").strip()


def test_sync_stops_when_both_machines_changed_the_same_memory(env, capsys, tmp_path):
    remote = bare(env)
    journal = env / "journal"
    log(env, NOTES)
    gitops.run(journal, "remote", "add", "origin", str(remote))
    cli.main(["sync", "--apply"])
    other = _other_machine(env, tmp_path, remote)
    note = next((journal / "notes").rglob("*.md")).relative_to(journal).as_posix()
    (other / note).write_text("laptop edit", encoding="utf-8")
    gitops.run(other, "commit", "-q", "-am", "laptop edit")
    gitops.run(other, "push", "-q", "origin", "main")
    (journal / note).write_text("desktop edit", encoding="utf-8")
    gitops.commit_paths(journal, [note], "desktop edit")
    head, remote_head = (gitops.run(journal, "rev-parse", "HEAD").strip(), gitops.run(remote, "rev-parse", "main").strip())
    assert cli.main(["sync", "--apply"]) == 9  # SYNC_BLOCKED
    assert gitops.run(journal, "rev-parse", "HEAD").strip() == head and not gitops.dirty_files(journal)
    assert gitops.run(remote, "rev-parse", "main").strip() == remote_head  # nothing overwritten
    assert (journal / note).read_text(encoding="utf-8") == "desktop edit"


# ---------- dream ----------

def test_dream_proposes_without_editing(env, capsys):
    log(env, NOTES + [
        {"type": "decision", "title": "Use PostgreSQL for production servers", "body": "Actually MySQL was chosen.", "scope": "global"}])
    before = commits(env)
    _, r = out_json(capsys, ["dream", "--stale-days", "0"])
    assert r["edits_made"] == 0 and commits(env) == before
    assert r["possible_duplicates"] or r["possible_contradictions"]


def test_all_skills_ship(env):
    root = Path(cli.__file__).parent / "skills"
    for name in cli.SKILLS:
        text = (root / name / "SKILL.md").read_text(encoding="utf-8")
        assert text.startswith("---\nname: " + name)


# ---------- supersede and quick capture ----------

def test_quick_capture_previews_then_saves(env, capsys):
    argv = ["log", "--type", "decision", "--title", "Use SQLite for the cache", "--body", "One file, no server.",
            "--tags", "db,cache", "--scope", "global"]
    _, prev = out_json(capsys, argv)
    assert prev["mode"] == "preview" and prev["accepted"][0]["tags"] == ["db", "cache"]
    assert ids() == []
    assert cli.main(argv + ["--apply"]) == 0
    assert len(ids()) == 1
    assert cli.main(["log", "--title", "half a memory"]) == 2
    assert cli.main(["log", "--file", "x.json", "--title", "both"]) == 2


def test_supersede_replaces_without_losing_history(env, capsys):
    log(env, NOTES)
    old = next(n.id for n in Journal(config.load()).load_notes() if "PostgreSQL" in n.title)
    before = commits(env)
    argv = ["log", "--type", "decision", "--title", "Use SQLite for production", "--body", "Postgres was overkill.",
            "--scope", "global", "--supersedes", old[:14]]
    _, prev = out_json(capsys, argv)
    assert prev["accepted"][0]["supersedes"] == old
    assert Journal(config.load()).get(old).status == "active"  # preview changes nothing
    _, rec = out_json(capsys, argv + ["--apply"])
    assert rec["added"][0]["supersedes"] == old
    assert Journal(config.load()).get(old).status == "superseded"
    _, hits = out_json(capsys, ["recall", "postgresql production"])
    assert all(h["id"] != old for h in hits["results"])
    # one commit holds both the new memory and the status change
    j = env / "journal"
    assert commits(env) >= before
    msg = subprocess.run(["git", "-C", str(j), "log", "-1", "--format=%B"], capture_output=True, text=True).stdout
    assert f"Supersedes: {old}" in msg
    changed = subprocess.run(["git", "-C", str(j), "show", "--name-only", "--format=", "HEAD"],
                             capture_output=True, text=True).stdout
    assert old in changed


def test_supersede_rules(env, capsys):
    log(env, NOTES)
    pg = next(n.id for n in Journal(config.load()).load_notes() if "PostgreSQL" in n.title)
    base = ["log", "--type", "decision", "--title", "Something else", "--body", "Changed my mind."]
    _, r = out_json(capsys, base + ["--scope", "global", "--supersedes", "nope"])
    assert r["rejected"] and "no memory" in r["rejected"][0]["reason"]
    _, r = out_json(capsys, base + ["--scope", "project", "--project", "x", "--supersedes", pg])
    assert r["rejected"] and "global" in r["rejected"][0]["reason"]
    out_json(capsys, ["rate", pg, "wrong"])
    _, r = out_json(capsys, base + ["--scope", "global", "--supersedes", pg])
    assert r["rejected"] and "disputed" in r["rejected"][0]["reason"]


def test_same_title_warning_suggests_supersedes(env, capsys):
    log(env, NOTES)
    _, r = out_json(capsys, ["log", "--type", "decision", "--title", "Use PostgreSQL for production",
                             "--body", "Different reason now.", "--scope", "global"])
    assert any("supersedes" in w for w in r["warnings"])


# ---------- session-start hook ----------

def test_install_hook_previews_applies_and_removes(env, capsys):
    settings = env / "settings.json"
    settings.write_text(json.dumps({"model": "x", "hooks": {"SessionStart": [
        {"hooks": [{"type": "command", "command": "echo hi"}]}]}}), encoding="utf-8")
    original = settings.read_text(encoding="utf-8")
    assert cli.main(["install-hook", "--settings", str(settings)]) == 0
    assert settings.read_text(encoding="utf-8") == original  # preview only
    assert cli.main(["install-hook", "--settings", str(settings), "--apply"]) == 0
    data = json.loads(settings.read_text(encoding="utf-8"))
    cmds = [h["command"] for g in data["hooks"]["SessionStart"] for h in g["hooks"]]
    assert cmds == ["echo hi", "jeff sniff --hook"] and data["model"] == "x"
    assert (env / "settings.json.jeff-backup").read_text(encoding="utf-8") == original
    assert cli.main(["install-hook", "--settings", str(settings), "--apply"]) == 0  # idempotent
    assert len(json.loads(settings.read_text(encoding="utf-8"))["hooks"]["SessionStart"]) == 2
    assert cli.main(["install-hook", "--settings", str(settings), "--remove", "--apply"]) == 0
    assert json.loads(settings.read_text(encoding="utf-8")) == json.loads(original)


def test_install_hook_refuses_broken_settings(env):
    settings = env / "settings.json"
    settings.write_text("{not json", encoding="utf-8")
    assert cli.main(["install-hook", "--settings", str(settings), "--apply"]) == 2
    assert settings.read_text(encoding="utf-8") == "{not json"


def test_sniff_hook_never_fails(env, capsys, monkeypatch):
    monkeypatch.setenv("JEFF_JOURNAL", str(env / "missing-journal"))
    capsys.readouterr()
    assert cli.main(["sniff", "--hook"]) == 0
    assert capsys.readouterr().err == ""
