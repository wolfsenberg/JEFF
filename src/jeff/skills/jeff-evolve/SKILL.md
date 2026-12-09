---
name: jeff-evolve
description: Breed generations of JEFF flies on synthetic data and benchmark the fittest against random search and shuffled wiring. Takes several minutes. Run only when the user types /jeff-evolve.
disable-model-invocation: true
allowed-tools: Bash(jeff *)
---

# /jeff-evolve

1. Tell the user this takes several minutes, then run `jeff evolve` (pass `--generations N` or `--population N` if they asked for them).
2. Show the held-out table and the report path. Say plainly whether the evolved fly beat random search and whether real wiring beat shuffled wiring; do not round a loss into a win.
3. Recall settings change only with `--adopt`. Offer to run `jeff evolve --adopt` only if the evolved fly beat the current settings on the held-out test, and only with the user's go-ahead.
