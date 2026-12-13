"""Meaning search, with a tiny fake encoder: no model download, synthetic notes only."""

from __future__ import annotations

import json
import sqlite3
from pathlib import Path

import pytest

from jeff import cli, search, semantic
from jeff.notes import Note, content_hash

np = pytest.importorskip("numpy")

# Words that mean the same thing land on the same axis, so "flat-file database" finds the SQLite note.
AXES = {"sqlite": 0, "database": 0, "db": 0, "storage": 0, "flat-file": 0,
        "deploy": 1, "release": 1, "ship": 1,
        "cat": 2, "kitten": 2}


class FakeEncoder:
    label = "fake-v1"

    def __init__(self):
        self.np = np
        self.calls = 0

    def encode(self, texts, query=False):
        self.calls += len(texts)
        out = np.zeros((len(texts), 4), dtype=np.float32)
        for i, t in enumerate(texts):
            for w in t.lower().replace(".", " ").replace("?", " ").split():
                out[i, AXES.get(w, 3)] += 1.0
            out[i] /= np.linalg.norm(out[i]) or 1.0
        return out


def note(i, title, body, scope="global", status="active"):
    return Note(id=f"n{i}", type="decision", title=title, body=body, scope=scope, tags=[], source="test",
                created="2026-01-01T00:00:00Z", hash=content_hash(title, body), status=status)


NOTES = [note(1, "SQLite", "sqlite storage db"),
         note(2, "Release", "ship release deploy"),
         note(3, "Old db", "sqlite database", status="superseded"),
         note(4, "Other project db", "sqlite db", scope="project:other")]


def test_meaning_finds_a_paraphrase_keyword_search_misses():
    con = sqlite3.connect(":memory:")
    enc = FakeEncoder()
    hits = semantic.semantic_search(con, enc, NOTES, Path("."), "flat-file database", ["global"], 5, threshold=0.5)
    assert [h.id for h in hits] == ["n1"]  # superseded and other-project notes are never returned
    assert search.build_query("flat-file database") and "n1" not in [
        h.id for h in search.search(search.sync(Path(":memory:"), NOTES, Path(".")), "flat-file", ["global"])]


def test_threshold_abstains():
    enc = FakeEncoder()
    assert semantic.semantic_search(sqlite3.connect(":memory:"), enc, NOTES, Path("."), "kitten",
                                    ["global"], 5, threshold=0.5) == []


def test_embeddings_are_cached_by_hash():
    con = sqlite3.connect(":memory:")
    enc = FakeEncoder()
    semantic.semantic_search(con, enc, NOTES, Path("."), "db", None, 5)
    first = enc.calls
    semantic.semantic_search(con, enc, NOTES, Path("."), "db", None, 5)
    assert enc.calls == first + 1  # only the query was embedded again
    changed = [note(1, "SQLite", "sqlite storage db, now with WAL")] + NOTES[1:]
    semantic.semantic_search(con, enc, changed, Path("."), "db", None, 5)
    assert enc.calls == first + 1 + 1 + 1  # the edited memory + the query


def test_blend_fuses_keyword_and_meaning():
    con = search.sync(Path(":memory:"), NOTES, Path("."))
    sem = semantic.semantic_search(con, FakeEncoder(), NOTES, Path("."), "ship it", ["global"], 20)
    fts = search.search(con, "ship it", ["global"], 20)
    assert search.fuse(fts, sem, limit=5)[0].id == "n2"


@pytest.fixture
def env(tmp_path, monkeypatch):
    monkeypatch.setenv("JEFF_HOME", str(tmp_path / "home"))
    monkeypatch.setenv("JEFF_JOURNAL", str(tmp_path / "journal"))
    for k, v in {"GIT_AUTHOR_NAME": "Test", "GIT_AUTHOR_EMAIL": "test@example.invalid",
                 "GIT_COMMITTER_NAME": "Test", "GIT_COMMITTER_EMAIL": "test@example.invalid"}.items():
        monkeypatch.setenv(k, v)
    monkeypatch.chdir(tmp_path)
    assert cli.main(["init"]) == 0
    assert cli.main(["log", "--type", "decision", "--title", "Use SQLite for Atlas", "--body", "sqlite db, no server",
                     "--scope", "global", "--apply"]) == 0
    return tmp_path


def test_recall_semantic_without_model_is_a_clear_error(env, capsys):
    capsys.readouterr()
    assert cli.main(["recall", "flat-file database", "--engine", "semantic", "--json"]) != 0
    assert "SEMANTIC_UNAVAILABLE" in capsys.readouterr().out


def test_recall_semantic_with_encoder(env, capsys, monkeypatch):
    monkeypatch.setattr(semantic, "load", lambda home: FakeEncoder())
    monkeypatch.setitem(semantic.THRESHOLDS, "semantic", 0.0)  # the fake encoder's scale is not the model's
    capsys.readouterr()
    assert cli.main(["recall", "flat-file database", "--engine", "semantic", "--json"]) == 0
    out = json.loads(capsys.readouterr().out)
    assert out["engine"] == "semantic" and out["results"][0]["title"] == "Use SQLite for Atlas"


def test_semantic_info_without_model(env, capsys):
    capsys.readouterr()
    assert cli.main(["semantic", "--json"]) == 0
    out = json.loads(capsys.readouterr().out)
    assert out["installed"] is False and out["model"]["license"] == "MIT"


def _changed_mind(env, capsys, monkeypatch):
    """SQLite replaced by Postgres, so 'flat-file database' only matches the old option in meaning."""
    monkeypatch.setenv("JEFF_LINEAGE_MEANING", "0.3,0.0")  # the fake encoder's scale is not the model's
    capsys.readouterr()
    cli.main(["list", "--json"])
    old = json.loads(capsys.readouterr().out)[0]["id"]
    assert cli.main(["log", "--type", "decision", "--title", "Move Atlas to Postgres", "--body", "postgres cluster",
                     "--scope", "global", "--supersedes", old, "--apply"]) == 0
    return old


def test_recall_names_a_paraphrased_change_with_meaning(env, capsys, monkeypatch):
    _changed_mind(env, capsys, monkeypatch)
    capsys.readouterr()
    assert cli.main(["recall", "flat-file database", "--json"]) == 0
    assert json.loads(capsys.readouterr().out)["changed"] == []  # words alone miss the paraphrase
    monkeypatch.setattr(semantic, "for_lineage", lambda home: FakeEncoder())
    assert cli.main(["recall", "flat-file database", "--json"]) == 0
    changed = json.loads(capsys.readouterr().out)["changed"]
    assert len(changed) == 1 and changed[0]["by"] == "meaning"


def test_save_preview_warns_on_a_paraphrased_return(env, capsys, monkeypatch, tmp_path):
    _changed_mind(env, capsys, monkeypatch)
    f = tmp_path / "d.json"
    f.write_text(json.dumps({"source": "test", "notes": [{"type": "decision", "title": "Go back to flat-file storage",
                                                         "body": "a db file is enough", "scope": "global"}]}))
    monkeypatch.setattr(semantic, "for_lineage", lambda home: FakeEncoder())
    capsys.readouterr()
    assert cli.main(["log", "--file", str(f), "--json"]) == 0
    assert any("return to" in w for w in json.loads(capsys.readouterr().out)["warnings"])


def test_blend_is_the_default_once_the_model_is_installed(env, capsys, monkeypatch):
    capsys.readouterr()
    assert cli.main(["recall", "sqlite", "--json"]) == 0
    assert json.loads(capsys.readouterr().out)["engine"] == "fts"  # no model: keyword search
    monkeypatch.setattr(semantic, "installed", lambda home: True)
    monkeypatch.setattr(semantic, "available", lambda: True)
    monkeypatch.setattr(semantic, "for_lineage", lambda home: FakeEncoder())
    assert cli.main(["recall", "sqlite", "--json"]) == 0
    assert json.loads(capsys.readouterr().out)["engine"] == "blend"
    monkeypatch.setenv("JEFF_NO_SEMANTIC", "1")
    assert cli.main(["recall", "sqlite", "--json"]) == 0
    assert json.loads(capsys.readouterr().out)["engine"] == "fts"
