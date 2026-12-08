"""Fly-brain tests. A tiny SYNTHETIC circuit (labelled so) tests the mechanics; one test checks the real
FlyWire circuit when it has been built locally and is skipped otherwise."""

from __future__ import annotations

import json
import os
import random
from collections import Counter
from pathlib import Path

import pytest

from jeff import cli, config, search
from jeff.brain import mushroom as mb
from jeff.brain.lab import distractors, metrics
from jeff.notes import Note, content_hash


def synthetic_circuit(n_pn=60, n_kc=600, per_kc=6, seed=0) -> mb.Circuit:
    rng = random.Random(seed)
    edges = [(rng.randrange(n_pn), k, rng.randint(1, 8)) for k in range(n_kc) for _ in range(per_kc)]
    return mb.Circuit(n_pn, n_kc, edges, "synthetic-test-circuit")


def note(i, title, body, scope="global"):
    return Note(id=i, type="fact", title=title, body=body, scope=scope, tags=[], created="2026-01-01T00:00:00Z",
                hash=content_hash(title, body))


P = mb.Params(threshold=0.0)


def test_circuit_is_labelled_synthetic():
    assert "synthetic" in synthetic_circuit().label


def test_shuffle_preserves_degrees_and_weights():
    c = synthetic_circuit()
    s = c.shuffled(3)
    assert Counter(p for p, _, _ in c.edges) == Counter(p for p, _, _ in s.edges)
    assert Counter(k for _, k, _ in c.edges) == Counter(k for _, k, _ in s.edges)
    assert sorted(w for *_, w in c.edges) == sorted(w for *_, w in s.edges)
    assert [k for _, k, _ in c.edges] != [k for _, k, _ in s.edges]


def test_fingerprint_is_sparse_and_deterministic():
    c = synthetic_circuit()
    a = c.fingerprint("lidar drops frames on usb hub", P, fraction=0.05)
    b = c.fingerprint("lidar drops frames on usb hub", P, fraction=0.05)
    assert a == b
    assert len(a) == round(0.05 * c.active_kcs)


def test_similar_text_shares_more_kcs_than_unrelated_text():
    c = synthetic_circuit()
    base = c.fingerprint("database migration rollback plan", P, fraction=0.1)
    near = c.fingerprint("rollback the database migrations", P, fraction=0.1)
    far = c.fingerprint("banana bread oven recipe", P, fraction=0.1)
    assert len(base & near) > len(base & far)


def test_habituation_weights_rare_kcs_higher():
    q = frozenset({1, 2})
    fps = [frozenset({1}), frozenset({1}), frozenset({1, 2})]
    w = mb.habituation(fps, q)
    assert w[2] > w[1]


def test_pack_roundtrip():
    fp = frozenset({0, 7, 4886})
    assert mb.unpack(mb.pack(fp)) == fp


def test_fly_search_finds_note_and_respects_scope(tmp_path):
    c = synthetic_circuit()
    notes = [
        note("n1", "Lidar drops frames on a weak USB hub", "Give the lidar its own powered port.", "project:bot"),
        note("n2", "Banana bread", "Bake at 180 degrees for an hour.", "project:bot"),
        note("n3", "Lidar USB hub", "Same words, other project.", "project:web"),
    ]
    con = search.sync(tmp_path / "i.sqlite3", notes, tmp_path)
    hits = search.fly_search(con, c, P, notes, tmp_path, "lidar usb frames", ["global", "project:bot"], 5)
    assert hits[0].id == "n1"
    assert all(h.scope != "project:web" for h in hits)
    # second call is served from the fingerprint cache
    assert con.execute("SELECT COUNT(*) FROM fly_fp").fetchone()[0] == 3
    con.close()


def test_fuse_combines_rankings():
    h = lambda i: search.Hit(i, "fact", "global", "", "", i, "", 0.0)  # noqa: E731
    fused = search.fuse([h("a"), h("b")], [h("b"), h("c")], limit=3)
    assert [x.id for x in fused][0] == "b"


def test_distractors_are_deterministic():
    spec = {"per_project": 3, "seed": 1, "vocab": {"p": ["a1", "b2", "c3", "d4", "e5", "f6", "g7", "h8"]}}
    assert [n.title for n in distractors(spec)] == [n.title for n in distractors(spec)]


def test_metrics_count_scope_leaks():
    notes = [note("x", "t", "b", "project:a")]
    rows = [{"q": {"q": "t", "project": "b", "expect": [], "kind": "scope_trap"}, "ids": ["x"], "ms": 1.0}]
    assert metrics(rows, notes)["scope_leaks"] == 1


def test_recall_with_fly_engine_and_no_brain_is_explicit(tmp_path, monkeypatch):
    monkeypatch.setenv("JEFF_HOME", str(tmp_path / "home"))
    monkeypatch.setenv("JEFF_JOURNAL", str(tmp_path / "journal"))
    for k in ("GIT_AUTHOR_NAME", "GIT_COMMITTER_NAME"):
        monkeypatch.setenv(k, "Test")
    for k in ("GIT_AUTHOR_EMAIL", "GIT_COMMITTER_EMAIL"):
        monkeypatch.setenv(k, "test@example.invalid")
    monkeypatch.chdir(tmp_path)
    cli.main(["init"])
    assert cli.main(["recall", "anything", "--engine", "fly"]) == 8  # SIMULATION_UNAVAILABLE, no fake result


REAL = Path(os.environ.get("LOCALAPPDATA", Path.home() / ".local" / "share")) / "jeff" / "brain" / "mushroom_body_v783.json.gz"


@pytest.mark.skipif(not REAL.exists(), reason="real FlyWire circuit not built on this machine")
def test_real_circuit_matches_flywire_counts():
    c = mb.Circuit.load(REAL)
    counts = c.info["counts"]
    assert counts["kc"] == 5177 and counts["pn_total_annotated"] == 685
    assert c.n_pn == counts["pn_with_kc_output"] and c.active_kcs == counts["kc_with_pn_input"]
    assert len(c.edges) == counts["pn_kc_edges"]
    mean_inputs = len(c.edges) / c.active_kcs
    assert 4 < mean_inputs < 8  # KCs receive a handful of PN inputs ("claws")
