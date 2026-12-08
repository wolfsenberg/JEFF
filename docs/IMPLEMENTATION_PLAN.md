# Implementation plan

Design rule: **markdown + git is the memory.** Every fly circuit ranks, suggests or detects; none of them deletes or
rewrites a memory. Each circuit is benchmarked against a plain-software baseline and against randomly scrambled
wiring, and results are published whether the fly wins or loses.

```
/jeff-log (approved) ──► notes/*.md ──commit──► journal repo (private)
                             │
                             ▼
         index cache (FTS5 today; fly fingerprints next), outside git
                             │
         /jeff-recall · /jeff-sniff · /jeff-dream · /jeff-lab
```

## Phase 1: memory base ✅ done

- [x] `jeff init / doctor / status / log / recall / list / get / install-skills`
- [x] Markdown notes with strict frontmatter; one commit per approved note; generated `INDEX.md`
- [x] Preview by default; idempotency keys (replay = same receipt, changed content = CONFLICT)
- [x] Exact duplicate detection; same-title warning (possible contradiction, nothing overwritten)
- [x] Secret rejection without echoing; project vs global scope; no cross-project recall unless `--all-projects`
- [x] FTS5 keyword search with abstention
- [x] Skills: `/jeff-log`, `/jeff-recall`, `/jeff-status` (Claude Code + Codex)
- [x] 20 tests passing

## Phase 2: mushroom body (next)

- [ ] Verify and download (with consent) FlyWire v783 cell-type annotations; record source, license and checksum
- [ ] Extract the PN → KC → MBON / DAN subgraph from `2025_Connectivity_783.parquet` (download with consent, keep outside git)
- [ ] Local text embedding model (small, runs on CPU or a 6 GB laptop GPU), projected onto PN channels: the "smell" of a note
- [ ] KC fingerprint = top-k KC activation through the real PN→KC weights (sparse, ~5%)
- [ ] `jeff recall --engine fly|fts|hybrid`; benchmark vs FTS, plain embeddings and shuffled-wiring control
- [ ] 30+ synthetic labeled queries: Recall@5, MRR@5, abstention, latency

## Phase 3: learning and novelty

- [ ] `/jeff-rate` → dopamine-style KC→MBON weight updates (bounded, logged, reversible)
- [ ] Novelty signal in `/jeff-log` preview ("you already told me this")
- [ ] `/jeff-sniff` + SessionStart hook: smell the current project, surface memories (read-only)

## Phase 4: compass, forgetting, sleep

- [ ] Central-complex ring as current-project tracker (vs last-folder baseline)
- [ ] Active-forgetting ranking decay (ranking only, never deletes)
- [ ] `/jeff-dream` → consolidation proposals as a branch + pull request for owner review
- [ ] `/jeff-rewind` (git history), `/jeff-forget` (preview + confirm)

## Phase 5: showpieces and sync

- [ ] `/jeff-sync`: owner-approved push to a private remote; no force push
- [ ] `/jeff-lab`: public benchmark repo (synthetic data only)
- [ ] `/jeff-scan`: profile brain-scan image from real runs
- [ ] `/jeff-fly`: flygym (NeuroMechFly v2) virtual fly odor-navigation video

## Open decisions for the owner

- Journal remote: name of the private GitHub repo, and when to push
- JEFF is GPL-3.0-only. fly-brain is GPL-2.0: keep it in a separate process or repo unless its terms are confirmed to allow "or later" use
- Consent to download the ~100 MB wiring file and the FlyWire annotations
