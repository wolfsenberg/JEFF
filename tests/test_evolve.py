"""Evolution tests. A SYNTHETIC fitness landscape tests the genetic algorithm; no real circuit needed."""

from __future__ import annotations

import random

import pytest

from jeff import cli
from jeff.brain import evolve as ev
from jeff.brain.mushroom import Params

TARGET = tuple(len(ev.GENES[k]) - 1 for k in ev.NAMES)  # a corner of gene space, far from the ancestor


def closeness(g):
    """Synthetic fitness: 1.0 at TARGET, lower the further away."""
    return 1.0 - sum(abs(a - b) for a, b in zip(g, TARGET)) / sum(TARGET)


def test_ancestor_is_the_default_fly():
    assert ev.to_params(ev.ancestor()) == Params()


def test_mutation_and_crossover_stay_inside_gene_space():
    rng = random.Random(1)
    g = ev.ancestor()
    for _ in range(500):
        g = ev.mutate(ev.crossover(g, ev.random_genome(rng), rng), rng)
        assert all(0 <= i < len(ev.GENES[k]) for i, k in zip(g, ev.NAMES))
        ev.to_params(g)  # every genome is a valid fly


def test_evolution_is_deterministic_and_never_loses_its_champion():
    a = ev.evolve(closeness, seed=3, population=8, generations=5)
    b = ev.evolve(closeness, seed=3, population=8, generations=5)
    assert a["genome"] == b["genome"] and a["history"] == b["history"]
    bests = [h["best"] for h in a["history"]]
    assert len(bests) == 6
    assert bests == sorted(bests)  # elitism: the best fly survives each generation
    assert a["fitness"] > closeness(ev.ancestor())
    assert a["evals"] <= 8 * 6
    assert a["history"][1]["parents"]  # champions after generation 0 have a family


def test_random_search_uses_exactly_the_same_budget():
    evo = ev.evolve(closeness, seed=0, population=6, generations=3)
    rnd = ev.random_search(closeness, evo["evals"], seed=0)
    assert rnd["evals"] == evo["evals"] == len(evo["trace"]) == len(rnd["trace"])
    assert rnd["trace"] == sorted(rnd["trace"])


def test_evolution_beats_random_search_on_a_smooth_landscape():
    """Sanity check of the algorithm itself on a landscape built for it; says nothing about memory search."""
    wins = 0
    for seed in range(5):
        evo = ev.evolve(closeness, seed=seed, population=10, generations=8)
        rnd = ev.random_search(closeness, evo["evals"], seed=seed)
        wins += evo["fitness"] > rnd["fitness"]
    assert wins >= 4


def test_evolve_command_needs_a_brain(tmp_path, monkeypatch, capsys):
    monkeypatch.setenv("JEFF_HOME", str(tmp_path / "home"))
    monkeypatch.setenv("JEFF_JOURNAL", str(tmp_path / "journal"))
    assert cli.main(["evolve"]) == cli.EXIT["SIMULATION_UNAVAILABLE"]
    assert "jeff brain download" in capsys.readouterr().err


def test_evolve_rejects_silly_sizes(tmp_path, monkeypatch):
    monkeypatch.setenv("JEFF_HOME", str(tmp_path / "home"))
    monkeypatch.setenv("JEFF_JOURNAL", str(tmp_path / "journal"))
    (tmp_path / "home" / "brain").mkdir(parents=True)
    (tmp_path / "home" / "brain" / "mushroom_body_v783.json.gz").write_bytes(b"")
    assert cli.main(["evolve", "--population", "500"]) == cli.EXIT["INVALID_INPUT"]


@pytest.mark.parametrize("g", [ev.ancestor(), TARGET, tuple(0 for _ in ev.NAMES)])
def test_report_renders(g):
    m = {"recall@5": 1.0, "mrr@5": 0.9, "abstain_correct": 0.5, "false_abstain": 0}
    p = {"case_set": "x", "date": "d", "seed": 0, "population": 2, "generations": 1, "budget": 3, "minutes": 0.1,
         "params": {"evolved": ev.to_params(g).__dict__},
         "history": [{"generation": 0, "champion": "g0-00", "parents": [], "best": 0.5, "mean": 0.4, "evals": 2}],
         "trace": {"evolved": [0.4, 0.5, 0.5], "random search": [0.4, 0.4, 0.45]},
         "results": {n: {"dev": m, "test": m} for n in ("fts", "ancestor (defaults)", "jeff lab grid",
                                                        "random search", "evolved", "evolved, shuffled wiring")}}
    out = ev.render(p)
    assert "Family tree" in out and "founder" in out and "| 3 | 0.5 | 0.45 |" in out
