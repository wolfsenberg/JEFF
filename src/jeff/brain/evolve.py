"""`jeff evolve`: breed generations of flies and keep the fittest.

Rating memories (`jeff rate`) is *learning*: one fly changing during its life. This is *evolution*: a population
of flies, each with its own genes, competing over generations.

What evolves: the engineered settings of the fly's smell encoding and search (its "genes"). Never the real
FlyWire wiring, never a memory. Genes take values from fixed steps, so evaluations are cacheable.

Fitness: the same dev-split objective `jeff lab` tunes for (finding the right memory and correctly finding
nothing). Baselines it must beat: random search with exactly the same number of fitness evaluations, and the
`jeff lab` grid. Everything is reported on the held-out test split, and the evolved genes are also run on
shuffled wiring. Inspired by evolution; measured in the model.
"""

from __future__ import annotations

import json
import random
import tempfile
import time
from dataclasses import asdict, replace
from pathlib import Path
from typing import Callable

from .mushroom import Circuit, Params

GENES: dict[str, tuple] = {
    "pn_per_feature": (1, 2, 3, 4, 5, 6),
    "trigram_weight": (0.0, 0.25, 0.5, 0.75, 1.0),
    "title_weight": (1.0, 1.5, 2.0, 2.5, 3.0),
    "note_active": (0.05, 0.075, 0.1, 0.15, 0.2, 0.25),
    "query_active": (0.025, 0.05, 0.075, 0.1, 0.15),
    "threshold": (0.2, 0.25, 0.3, 0.35, 0.4, 0.45, 0.5, 0.55, 0.6),
}
NAMES = list(GENES)
ELITE = 2
TOURNAMENT = 3

Genome = tuple[int, ...]  # one index into GENES[name] per gene


def ancestor() -> Genome:
    """The default fly: JEFF's built-in settings."""
    d = asdict(Params())
    return tuple(GENES[k].index(d[k]) for k in NAMES)


def to_params(g: Genome) -> Params:
    return replace(Params(), **{k: GENES[k][i] for k, i in zip(NAMES, g)})


def random_genome(rng: random.Random) -> Genome:
    return tuple(rng.randrange(len(GENES[k])) for k in NAMES)


def mutate(g: Genome, rng: random.Random, rate: float = 1.5 / len(GENES)) -> Genome:
    out = list(g)
    for i, k in enumerate(NAMES):
        if rng.random() < rate:
            step = rng.choice((-2, -1, -1, 1, 1, 2))
            out[i] = min(len(GENES[k]) - 1, max(0, out[i] + step))
    return tuple(out)


def crossover(a: Genome, b: Genome, rng: random.Random) -> Genome:
    return tuple(x if rng.random() < 0.5 else y for x, y in zip(a, b))


class Scorer:
    """Caches fitness per genome and records the best-so-far after every new evaluation."""

    def __init__(self, fitness: Callable[[Genome], float]):
        self.fitness = fitness
        self.cache: dict[Genome, float] = {}
        self.trace: list[float] = []

    def __call__(self, g: Genome) -> float:
        if g not in self.cache:
            self.cache[g] = self.fitness(g)
            self.trace.append(max(self.trace[-1] if self.trace else float("-inf"), self.cache[g]))
        return self.cache[g]

    @property
    def evals(self) -> int:
        return len(self.cache)

    def best(self) -> tuple[Genome, float]:
        g = max(self.cache, key=lambda k: (self.cache[k], k))
        return g, self.cache[g]


def evolve(fitness: Callable[[Genome], float], seed: int = 0, population: int = 10, generations: int = 6,
           log: Callable[[str], None] | None = None) -> dict:
    """Generational GA with elitism and tournament selection. Generation 0 holds the ancestor plus random flies."""
    rng = random.Random(seed)
    score = Scorer(fitness)
    pop = [{"id": "g0-00", "genome": ancestor(), "parents": []}]
    while len(pop) < population:
        pop.append({"id": f"g0-{len(pop):02d}", "genome": random_genome(rng), "parents": []})
    history = []
    for gen in range(generations + 1):
        for ind in pop:
            ind["fitness"] = score(ind["genome"])
        pop.sort(key=lambda i: (-i["fitness"], i["id"]))
        champ = pop[0]
        history.append({"generation": gen, "champion": champ["id"], "parents": champ["parents"],
                        "best": round(champ["fitness"], 4),
                        "mean": round(sum(i["fitness"] for i in pop) / len(pop), 4),
                        "genes": asdict(to_params(champ["genome"])), "evals": score.evals})
        if log:
            family = f" (child of {' × '.join(champ['parents'])})" if champ["parents"] else ""
            log(f"  generation {gen}: champion {champ['id']}{family} fitness {champ['fitness']:.3f}, "
                f"population mean {history[-1]['mean']:.3f}")
        if gen == generations:
            break

        def pick():
            return max(rng.sample(pop, min(TOURNAMENT, len(pop))), key=lambda i: (i["fitness"], i["id"]))

        nxt = [{"id": f"g{gen + 1}-{i:02d}", "genome": e["genome"], "parents": [e["id"]]}
               for i, e in enumerate(pop[:ELITE])]
        while len(nxt) < population:
            a, b = pick(), pick()
            child = mutate(crossover(a["genome"], b["genome"], rng), rng)
            nxt.append({"id": f"g{gen + 1}-{len(nxt):02d}", "genome": child, "parents": sorted({a["id"], b["id"]})})
        pop = nxt
    best, fit = score.best()
    return {"genome": best, "fitness": fit, "history": history, "evals": score.evals, "trace": score.trace}


def random_search(fitness: Callable[[Genome], float], budget: int, seed: int = 0) -> dict:
    """The baseline: the ancestor plus random flies until `budget` distinct ones have been scored."""
    rng = random.Random(seed + 10_000)
    score = Scorer(fitness)
    score(ancestor())
    while score.evals < budget:
        score(random_genome(rng))
    best, fit = score.best()
    return {"genome": best, "fitness": fit, "evals": score.evals, "trace": score.trace}


def run_evolve(circuit_file: Path, cases_file: Path, out_dir: Path, seed: int = 0, population: int = 10,
               generations: int = 6, log=print) -> Path:
    from . import lab

    cases = lab.load_cases(cases_file)
    real = Circuit.load(circuit_file)
    shuffled = [real.shuffled(s) for s in lab.SHUFFLE_SEEDS]
    with tempfile.TemporaryDirectory() as tmp:
        bench = lab.Bench(cases, Path(tmp))
        fitness = lambda g: lab.objective(bench.run("fly", real, to_params(g), "dev"))  # noqa: E731
        t0 = time.perf_counter()
        log(f"  breeding {population} flies for {generations} generations (seed {seed})…")
        evo = evolve(fitness, seed, population, generations, log)
        log(f"  random search with the same budget ({evo['evals']} flies)…")
        rnd = random_search(fitness, evo["evals"], seed)
        log("  jeff lab grid for reference…")
        grid_p, _ = lab.tune(bench, real, "fly", log)
        contenders = {"ancestor (defaults)": Params(), "jeff lab grid": grid_p,
                      "random search": to_params(rnd["genome"]), "evolved": to_params(evo["genome"])}
        results = {"fts": {s: bench.run("fts", None, None, s) for s in ("dev", "test")}}
        for name, p in contenders.items():
            results[name] = {s: bench.run("fly", real, p, s) for s in ("dev", "test")}
        results["evolved, shuffled wiring"] = {
            s: lab.average([bench.run("fly", c, to_params(evo["genome"]), s) for c in shuffled]) for s in ("dev", "test")}
        bench.con.close()
        minutes = (time.perf_counter() - t0) / 60

    stamp = time.strftime("%Y-%m-%d")
    payload = {
        "case_set": cases["name"], "date": stamp, "seed": seed, "population": population, "generations": generations,
        "budget": evo["evals"], "minutes": round(minutes, 1), "genes": {k: list(v) for k, v in GENES.items()},
        "params": {name: asdict(p) for name, p in contenders.items()},
        "history": evo["history"], "trace": {"evolved": evo["trace"], "random search": rnd["trace"]},
        "results": results,
    }
    out_dir.mkdir(parents=True, exist_ok=True)
    jpath = out_dir / f"evolve-{cases['name']}-{stamp}.json"
    jpath.write_text(json.dumps(payload, indent=1), encoding="utf-8")
    mpath = jpath.with_suffix(".md")
    mpath.write_text(render(payload), encoding="utf-8", newline="\n")
    return mpath


def render(p: dict) -> str:
    def row(name: str, m: dict) -> str:
        sd = f" ±{m['mrr@5_sd']}" if "mrr@5_sd" in m else ""
        return f"| {name} | {m['recall@5']} | {m['mrr@5']}{sd} | {m['abstain_correct']} | {m['false_abstain']} |"

    head = "| Fly | Recall@5 | MRR@5 | Abstain correct | False abstain |\n| --- | --- | --- | --- | --- |"
    lines = [
        f"# Evolving the fly: {p['case_set']} ({p['date']})", "",
        "Generated by `jeff evolve`. Synthetic notes and queries only. Inspired by evolution, measured in the model.", "",
        f"- {p['population']} flies × {p['generations']} generations, seed {p['seed']}: {p['budget']} distinct flies "
        f"scored on the dev split ({p['minutes']} min)",
        "- Genes: the engineered encoding and search settings. The FlyWire wiring itself is never changed.",
        "- Fitness: 0.7 × MRR@5 + 0.3 × correct abstention on dev (the `jeff lab` objective)",
        f"- Baseline: random search with the same budget ({p['budget']} flies), and the 24-setting `jeff lab` grid",
        "",
        "## Held-out test", "", head,
    ]
    order = ["fts", "ancestor (defaults)", "jeff lab grid", "random search", "evolved", "evolved, shuffled wiring"]
    lines += [row(n if n != "fts" else "keyword search (reference)", p["results"][n]["test"]) for n in order]
    lines += ["", "## Dev (fitness was measured here)", "", head]
    lines += [row(n if n != "fts" else "keyword search (reference)", p["results"][n]["dev"]) for n in order]
    lines += ["", "## Family tree of champions", "",
              "| Generation | Champion | Parents | Best fitness | Population mean | Flies scored so far |",
              "| --- | --- | --- | --- | --- | --- |"]
    for h in p["history"]:
        lines.append(f"| {h['generation']} | {h['champion']} | {' × '.join(h['parents']) or 'founder'} | "
                     f"{h['best']} | {h['mean']} | {h['evals']} |")
    ev, rs = p["trace"]["evolved"], p["trace"]["random search"]
    marks = sorted({min(n, len(ev)) for n in (1, 10, 20, 30, 40, 50, len(ev)) if n <= len(ev)})
    lines += ["", "## Best fitness after the same number of flies", "",
              "| Flies scored | Evolution | Random search |", "| --- | --- | --- |"]
    lines += [f"| {n} | {round(ev[n - 1], 4)} | {round(rs[min(n, len(rs)) - 1], 4)} |" for n in marks]
    lines += ["", "## Evolved genes", "", "```json", json.dumps(p["params"]["evolved"], indent=1), "```", "",
              "## How to read this", "",
              "- **evolved vs random search** answers whether evolution is worth it here: same budget, same fitness.",
              "- **evolved vs evolved, shuffled wiring** checks that the result still does not depend on the real wiring.",
              "- Fitness was measured on dev; only the held-out test rows are evidence. With 25 test queries, a few "
              "points either way is noise.", ""]
    return "\n".join(lines)
