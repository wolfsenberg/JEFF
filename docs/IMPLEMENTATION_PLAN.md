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

## Phase 2: mushroom body ✅ built and measured

- [x] FlyWire v783 cell types (flywire_annotations v3.2.0) and connectivity (fly-brain @72b04ce): pinned, SHA-256 verified, downloaded by `jeff brain download`, kept outside git
- [x] `jeff brain build`: PN→KC (27,848 connections), KC→MBON, DAN→KC and APL wiring extracted in ~3 s
- [x] KC fingerprint through the real PN→KC synapse counts, KC input normalisation, top-k inhibition, habituation weighting
- [x] `jeff recall --engine fts|fly|hybrid`; SQLite-cached fingerprints
- [x] `jeff lab`: 935 synthetic memories, 49 labelled queries (dev/test split), 5 shuffled-wiring seeds
- [x] Result: real wiring ≈ shuffled wiring; keyword search best; hybrid slightly below keyword. Default stays `fts`.
- [x] 32 tests passing (synthetic circuit + one real-circuit check)
- [ ] Not done: a local embedding model as the "smell" encoder (would test paraphrase recall, where words do not overlap)
- [x] Fixed: tiny journals no longer abstain (habituation starts from 600 background smells)
- [ ] Known limit: the fly over-answers unrelated questions (correct abstention 0.5 vs 0.75 for keyword); tune for abstention, not only Recall@5
- [x] Faster `jeff lab` (memoised fingerprints, 24-setting grid); re-run 2026-12-09: fly 0.57 vs shuffled 0.58 ± 0.04, hybrid 1.00 / MRR 0.88

## Phase 3: learning and novelty

- [x] `/jeff-rate` → dopamine-style KC→MBON weight updates (rule `kc-mbon-v1`, bounded, replayed from `feedback.jsonl` in git)
- [x] Novelty signal in `/jeff-log` preview ("fly: smells like …" / "fly: new smell")
- [x] `/jeff-sniff` + `--hook` output for a SessionStart hook (documented, not auto-installed)
- [ ] Benchmark learning against shuffled wiring and a per-memory counter
- [ ] Benchmark the novelty signal against the exact-duplicate check

## Phase 3b: evolution and everyday use

- [x] `jeff evolve`: genetic algorithm over the fly's engineered genes (elitism, tournament, crossover, mutation), random search with the same budget as baseline, held-out report with family tree
- [x] Result 2026-12-09: evolution beats random search on dev (0.95 vs 0.88) but overfits; held-out recall 0.62 vs random 0.81; shuffled wiring matches real. Nothing adopted.
- [ ] Larger dev split (and several evolution seeds) so the search stops overfitting 24 questions
- [x] `--supersedes`: replace an outdated memory in one commit; old one kept as superseded
- [x] Quick capture: `jeff log --type --title --body` without a JSON file
- [x] `jeff install-hook`: preview/apply/remove a Claude Code SessionStart hook; `sniff --hook` never fails a session

## Phase 3c: one memory, every agent

- [x] `jeff mcp`: stdlib MCP server (recall, sniff, get, log with approval code, status), same code path as the CLI
- [x] Recall works when the cache cannot be written (in-memory index); receipt write failures do not crash a save
- [x] Skills pass the user's question verbatim and tolerate agents that do not substitute `$ARGUMENTS`
- [x] `jeff install-hook --codex`
- [x] Parity tests: CLI root vs subfolder vs MCP identical; cross-agent duplicate detection; sandboxed cache

## Phase 3d: public evidence

- [x] `jeff bench locomo`: pinned, checksummed LoCoMo; keyword R@10 0.69, fly 0.29 vs shuffled 0.30, hybrid 0.64 (chance 0.03)
- [x] `jeff bench tokens`: session start ≈279 tokens (with the save nudge), recall ≈204 (text) / 349 (MCP, compact JSON)
- [x] Prior fly-wiring work cited; JEFF's result presented as an independent replication
- [ ] LongMemEval (≈280 MB; needs the owner's approval to download)

## Phase 3e: decision lineage (the golden feature)

- [x] `supersedes` stored in the memory's frontmatter; `jeff why` traces chains newest first (dates, agent, reason)
- [x] Recall names changes of mind; save preview warns on returns; session start lists recent changes; `/jeff-why`, `jeff_why` (MCP)
- [x] `jeff bench lineage`; independent held-out cases (v3): change named 0.93, recall false alarms 0.10, returns caught 0.75, save false alarms 0.30
- [x] Quieter save guard: naming an old option must come with topic overlap; fresh independent v5: save false alarms 0/16, returns caught 0.75 (0.63 without meaning), change named 0.71, recall false alarms 0.10
- [x] Paraphrased returns: optional local embeddings (bge-small) add a meaning check; tuned on v1-v3, held-out v4: change named 0.64 → 0.71, returns caught 0.50 → 0.63, no added false alarms. Small gain; many paraphrases still missed
- [x] Agent-level test (v4, Claude Sonnet, blind judge): proceeds with the replaced option 14/14 without memory, 0/14 with JEFF; lineage lines add 1/14 over search results alone
- [ ] Agent-level test with weaker or non-Claude models, as a `jeff bench` suite

## Phase 3f: meaning search (optional `semantic` extra)

- [x] `jeff semantic download`: bge-small-en-v1.5 INT8 ONNX (MIT), pinned commit, SHA-256; embeddings cached in the disposable index
- [x] Engines `semantic` and `blend` (keyword + meaning, reciprocal rank fusion); thresholds chosen on the lab dev split only
- [x] `jeff bench semantic`: LoCoMo R@10 keyword 0.69, meaning 0.65, blend 0.76; lab set already at ceiling for keywords
- [x] Blend is the default once the model is installed (query ≈14 ms extra on a quiet laptop); `--engine fts` or `JEFF_NO_SEMANTIC=1` for keywords
- [ ] Paraphrase-heavy independent set for recall, to see where a larger model would pay off

## Engineering

- [x] Same-named repos get separate project scopes (private repo-id hash; older memories keep their scope)
- [x] Session start nudges the agent to offer `/jeff-log` (approval still required)
- [x] CHANGELOG and v0.2.0
- [ ] Publish to PyPI (owner's approval; `jeff` is likely taken)
- [x] Tests on every push (GitHub Actions: Ubuntu 3.11/3.13, Windows 3.12); no data downloaded in CI

## Phase 4: compass, forgetting, sleep

- [ ] Central-complex ring as current-project tracker (vs last-folder baseline)
- [ ] Active-forgetting ranking decay (ranking only, never deletes)
- [x] `/jeff-dream` read-only report (near-duplicates, conflicting decisions, stale tasks)
- [ ] `/jeff-dream` proposals as a branch for owner review
- [x] `/jeff-rewind` (git history), `/jeff-forget` (preview + `--yes`)

## Phase 5: showpieces and sync

- [x] `/jeff-sync`: preview, `--set-remote`, `--apply`; never forces; brings in other machines' memories (fast-forward or one merge commit), stops on a conflicting memory
- [x] `jeff install-mcp cursor|gemini|--config` (preview, backup, remove)
- [x] CONTRIBUTING.md, SECURITY.md, issue templates
- [ ] `/jeff-scan`: profile brain-scan image from real runs
- [ ] `/jeff-fly`: flygym (NeuroMechFly v2) virtual fly odor-navigation video

## Open decisions for the owner

- Journal remote: name of the private GitHub repo, and when to push
- JEFF is GPL-3.0-only. fly-brain is GPL-2.0: keep it in a separate process or repo unless its terms are confirmed to allow "or later" use
- Consent to download the ~100 MB wiring file and the FlyWire annotations
