# Existing open-source MCP memory servers for Claude Code + Codex CLI (as of 2026-12-08)

Method note: repo metadata (stars, last push, latest release, license, archived flag) was pulled live from the GitHub API on 2026-12-08 via `gh api` and is **verified**. Feature claims come from each project's own README/docs (primary) unless marked as secondary. Community sentiment is from secondary blogs and is weaker evidence.

## 1. Per-system profile: storage, local-first, dependencies, license, activity, Windows, search, capture model

### Takeaway
Only **Basic Memory** combines plain-markdown storage, local-first operation, no LLM key or Docker, active maintenance, MCP support for both Claude Code and Codex, and capture that only happens on explicit request. It is the closest off-the-shelf match to the "backup brain". Mem0, Graphiti/Zep and claude-mem all depend on LLM extraction and/or DB infrastructure. OpenMemory is dead, and Letta has re-platformed into its own agent harness.

### Cited Findings

**Live GitHub snapshot (2026-12-08, verified via GitHub API)** — [GitHub API](https://api.github.com/repos)
| Repo | Stars | Last push | Latest release | License | Archived |
|---|---|---|---|---|---|
| basicmachines-co/basic-memory | 4,882 | 2026-12-08 | v1.1.0 (2026-12-06) | AGPL-3.0 | no |
| modelcontextprotocol/servers (memory lives in src/memory) | 92,644 | 2026-12-08 | v2.7.0 (2026-12-05) | NOASSERTION (moving MIT→Apache-2.0) | no |
| mem0ai/mem0 | 70,206 | 2026-12-04 | v2.2.1 (2026-09-25) | Apache-2.0 | no |
| mem0ai/mem0-mcp | — | 2026-03-24 | — | — | **yes (archived)** |
| getzep/graphiti | 33,389 | 2026-12-08 | v0.32.1 (2026-11-24) | Apache-2.0 | no |
| letta-ai/letta | 25,682 | 2026-10-18 (docs only) | 0.16.8 (2026-05-14) | Apache-2.0 | no, but V1 server retired |
| letta-ai/letta-code | 3,979 | 2026-12-08 | — | Apache-2.0 | no |
| oraios/serena | 32,051 | 2026-12-04 | v2.1.0 (2026-10-19) | NOASSERTION | no |
| thedotmack/claude-mem | 122,183 | 2026-12-08 | v17.3.0 (2026-12-08) | Apache-2.0 | no |
| doobidoo/mcp-memory-service | 2,193 | 2026-12-08 | v13.2.2 (2026-12-04) | Apache-2.0 | no |
| AVIDS2/memorix | 977 | 2026-12-06 | — | Apache-2.0 | no |
| danielmarbach/mnemonic | 32 | 2026-12-07 | — | Apache-2.0 | no |
| rwnalds/engram | 23 | 2026-08-14 | — | MIT | no |
| arctop/seamless | 7 | 2026-12-08 | — | MIT | no |

**Basic Memory (basicmachines-co/basic-memory)**
- Storage is Markdown files on disk (default `~/basic-memory`) plus a local SQLite index. "Just files plus a local SQLite index. No servers required." Files are the source of truth, and edits by hand or in Obsidian are picked up by sync. — [README](https://github.com/basicmachines-co/basic-memory)
- Format: YAML frontmatter (title/type/permalink/tags), an `## Observations` list (`- [category] fact #tag`), and `## Relations` as wikilinks (`- relates_to [[X]]`), which together form a traversable knowledge graph. — [README](https://github.com/basicmachines-co/basic-memory)
- Local install is free under AGPL-3.0, "air-gapped friendly", needs Python via `uv` (`uv tool install basic-memory`). The README badge says Python 3.12+. An optional paid cloud starts at $19/mo. — [README](https://github.com/basicmachines-co/basic-memory)
- Search is hybrid full-text plus vector ranking with **local FastEmbed embeddings** on SQLite or Postgres, with an optional local cross-encoder reranker (`jinaai/jina-reranker-v1-tiny-en`, off by default). A hosted reranker via LiteLLM/Cohere is opt-in only. — [README](https://github.com/basicmachines-co/basic-memory)
- Tools: `bm_write`, `bm_read`, `bm_edit`, `bm_move`, `bm_delete`, `bm_search`, `bm_list`, `bm_find`, `bm_context`, `bm_recent`, project and schema tools. All carry MCP read-only/destructive hints. — [README](https://github.com/basicmachines-co/basic-memory)
- Documented clients include Claude Code (`claude mcp add basic-memory -- uvx basic-memory mcp`) and Codex CLI (`[mcp_servers.basic-memory]` in `~/.codex/config.toml`). Codex still asks for approval on write/edit/delete because those tools are annotated destructive. — [README](https://github.com/basicmachines-co/basic-memory)
- Multi-agent sharing of one vault is documented. A `BASIC_MEMORY_READ_ONLY=true` plus `BASIC_MEMORY_INDEX_CHANGES=false` mode is recommended for secondary clients so that only one process indexes and writes. The indexer stamps `permalink:` into frontmatter during sync, which can produce git diffs. — [README](https://github.com/basicmachines-co/basic-memory)
- Capture is explicit by default: the LLM writes a note when asked ("Make a note on…"). The optional Claude Code plugin adds session-start briefings, pre-compaction checkpoints and an "opt-in capture output style". — [README](https://github.com/basicmachines-co/basic-memory)
- Cross-device sync for local installs is "Manual (Git, Syncthing, etc.)", so a git repo as the vault is a first-class pattern. — [README](https://github.com/basicmachines-co/basic-memory)
- Open issues as of Dec 2026 include "Smart App Control blocks unsigned Windows launcher for Basic Memory 0.24.1" (2026-11-16), "bm mcp startup … concurrent starts exceed client connect timeouts" (2026-10-10), and "bm_search fails in Claude Desktop on 1.0.0, could you cut a patch release?" (2026-12-02). — [GitHub issues search](https://github.com/basicmachines-co/basic-memory/issues)

**Official MCP "memory" server (modelcontextprotocol/servers/src/memory)**
- Storage is a single **JSONL** knowledge-graph file (`MEMORY_FILE_PATH`, default `memory.jsonl` in the server directory). The README warns that under npx the default can be deleted by npm cache clearing, so you must set an absolute path. — [README](https://github.com/modelcontextprotocol/servers/blob/main/src/memory/README.md)
- The model is entities, relations and observations. `search_nodes` matches the query against entity names, types and observation content. No embeddings and no FTS index are documented. — [README](https://github.com/modelcontextprotocol/servers/blob/main/src/memory/README.md)
- Every write rewrites the whole file under a cross-process lock file. Multiple clients sharing one file is supported. Cost grows linearly: about 24 MB and 0.4 s per write at 100k entities. The lock is unsafe on network filesystems. — [README](https://github.com/modelcontextprotocol/servers/blob/main/src/memory/README.md)
- Runs on Node via `npx`; Windows needs a `cmd /c` wrapper. Docker is optional. No LLM key is required. Capture is explicit: the agent calls tools. — [README](https://github.com/modelcontextprotocol/servers/blob/main/src/memory/README.md)
- Actively maintained: memory-specific fixes landed 2026-12-05 (lock heartbeat, permission bits), and the server supports the 2026-07-28 protocol era. — [commit log, src/memory](https://github.com/modelcontextprotocol/servers/commits/main/src/memory)

**Mem0 / OpenMemory**
- Mem0 "requires an LLM to function". The default is OpenAI `gpt-5-mini` for extraction and `text-embedding-3-small` for embeddings; other providers are configurable. Extraction is "single-pass ADD-only… one LLM call", with entity extraction and linking. Memories accumulate rather than being overwritten. — [mem0 README](https://github.com/mem0ai/mem0)
- The self-hosted server is `docker compose up`, with auth on by default. Hybrid search with BM25 needs the NLP extra. — [mem0 README](https://github.com/mem0ai/mem0)
- **OpenMemory was removed from the mem0 monorepo** in commit "chore: remove OpenMemory from the monorepo (#6530)" on 2026-07-29 (verified via GitHub API). — [mem0 commits](https://github.com/mem0ai/mem0/commits/main/openmemory)
- **mem0ai/mem0-mcp is archived**, with its last push on 2026-03-24 (verified). — [mem0-mcp](https://github.com/mem0ai/mem0-mcp)
- Secondary sources say OpenMemory was formally deprecated in May 2026 and folded into the Docker+Postgres self-hosted server, losing its dashboard and MCP-specific integration. — [chatforest review](https://chatforest.com/reviews/mem0-mcp-server/); [contextbolt](https://contextbolt.com/blog/mem0-mcp/) (unverified against an official notice)
- The hosted MCP endpoint `https://mcp.mem0.ai/mcp/` requires a Mem0 API key. — [contextbolt](https://contextbolt.com/blog/mem0-mcp/) (secondary)
- Graph memory is reported to be paywalled on the hosted platform. — [libhunt/dev.to roundup](https://www.libhunt.com/posts/1511025-best-mcp-memory-servers-for-teams-in-2026-context-cloud-vs-mem0-vs-basic-memory-vs-claude-mem-vs-mempalace) (secondary)

**Graphiti / Zep**
- Graphiti is a Python framework for temporal context graphs: entities and facts with validity windows, plus episodes. — [graphiti README](https://github.com/getzep/graphiti)
- It requires a graph DB (Neo4j 5.26, FalkorDB, Amazon Neptune, or the embedded "Relate", Python 3.11+, no server) **and** an LLM. It defaults to OpenAI for inference and embeddings and "works best with LLM services that support Structured Output". Ollama, vLLM and LM Studio work via OpenAI-compatible endpoints. — [graphiti README](https://github.com/getzep/graphiti)
- The reference MCP server is Docker Compose with FalkorDB by default (Neo4j alternative), HTTP at `localhost:8000/mcp/`, and "the server has no authentication". It needs an OpenAI (or other provider) key, and episodes are processed asynchronously through a queue. — [graphiti mcp_server README](https://github.com/getzep/graphiti/tree/main/mcp_server)
- Capture is automatic LLM extraction of entities and facts from each episode you add. — [graphiti README](https://github.com/getzep/graphiti)

**Letta (formerly MemGPT)**
- The `letta-ai/letta` README now says the "current source code lives in letta-ai/letta-code". The "archive branch contains the retired Letta V1 API server". Install is `npm install -g @letta-ai/letta-code`, then run `letta` / `letta server`. — [letta README](https://github.com/letta-ai/letta)
- Letta is a full agent harness and runtime (TUI, App Server, channels, Letta Cloud), not a drop-in memory MCP server for Claude Code or Codex. — [letta README](https://github.com/letta-ai/letta)

**Serena memories (oraios/serena)**
- Memories are plain Markdown files. Project memories live in `.serena/memories/`; global ones live in `~/.serena/memories/global/`. Topics map to subfolders, and `mem:` cross-references link memories. — [Serena docs: Memories](https://oraios.github.io/serena/02-usage/045_memories.html)
- Tools: `list_memories`, `read_memory`, `write_memory`, `rename_memory`. Serena "deliberately avoids built-in semantic or lexical retrieval": the agent reads memories by name, and grep is a complement. — [Serena docs](https://oraios.github.io/serena/02-usage/045_memories.html)
- The docs suggest making `~/.serena/memories/` its own git repo. Automatic onboarding writes memories on first activation; it can be disabled with `no-onboarding`, or all memory tools with `no-memories`. — [Serena docs](https://oraios.github.io/serena/02-usage/045_memories.html)
- Memory is a side feature of a coding-toolkit MCP server built on language servers. — [Serena README](https://github.com/oraios/serena)

**claude-mem (thedotmack/claude-mem)**
- It is **automatic capture**: hooks on SessionStart, UserPromptSubmit, Pre/PostToolUse, Stop and others send every tool call to a local Bun worker. An "observer" LLM turns that activity into observations and summaries. — [README](https://github.com/thedotmack/claude-mem)
- Storage is SQLite at `~/.claude-mem/claude-mem.db`, with FTS5 keyword search plus Chroma for vectors. — [README](https://github.com/thedotmack/claude-mem)
- The observer LLM is the paid claude-mem observer (30-day trial), your own OpenRouter or Gemini key, or your Anthropic plan. The installer requires a browser sign-in to claude-mem, and an optional cmem.ai cloud sync exists. A `<private>` tag excludes content from storage. — [README](https://github.com/thedotmack/claude-mem)
- Supports Claude Code, Codex, Cursor and others. Windows has a native launcher at `%LOCALAPPDATA%\claude-mem\bin\claude-mem.exe`. A `save_memory` tool exists for intentional notes. — [README](https://github.com/thedotmack/claude-mem)
- A secondary review estimates the per-observation LLM compression cost at about $0.002–0.01 per call, and raises a durability concern that SQLite is the only copy. — [search summary of dev.to comparisons](https://dev.to/vainamoinen/vainamoinen-vs-mempalace-vs-claude-mem-a-source-code-level-comparison-of-ai-agent-memory-systems-4bk4) (secondary)

**mcp-memory-service (doobidoo)**
- Python. Storage is SQLite (sqlite-vec) with **local ONNX embeddings**; Cloudflare, Hybrid and Milvus backends are optional. Search is semantic plus BM25. It includes a web dashboard on :8000, REST, OAuth and MCP. — [README](https://github.com/doobidoo/mcp-memory-service)
- It advertises capturing context "automatically" via Claude Code and Codex hooks, plus "autonomous consolidation" (clustering, compression). Hooks are configurable, and MCP tools allow explicit storage. It can ingest Markdown, but its store is a DB, not markdown files. — [README](https://github.com/doobidoo/mcp-memory-service)

**Small markdown-native servers (low adoption)**
- danielmarbach/mnemonic: "local MCP memory server backed by plain markdown + JSON files, synced via git. No database. Project-scoped memory with semantic search." It has 32 stars and was active 2026-12-07. — [GitHub](https://github.com/danielmarbach/mnemonic)
- rwnalds/engram: git-backed markdown vault, "no vector DB", with a dashboard. It has 23 stars and was last pushed 2026-08-14. — [GitHub](https://github.com/rwnalds/engram)
- arctop/seamless: a single Go binary, MCP plus markdown files, with hooks for Claude Code and Codex CLI. It has 7 stars. — [GitHub](https://github.com/arctop/seamless)
- AVIDS2/memorix: a cross-agent memory layer (Claude Code, Codex, etc.) with 977 stars. Its storage format was not verified. — [GitHub](https://github.com/AVIDS2/memorix)
- credp/memory-mcp is described as an MCP interface to a git repo of markdown files, read-only by default, with history and diff tools. — [glama listing](https://glama.ai/mcp/servers/credp/memory-mcp). The GitHub API returned 404 for that path, so its status is unverified.

### Inferences
- For the stated requirements (explicit-only, local, private, multi-agent, markdown in git), Basic Memory matches almost every point out of the box. Basic Memory's own README lists git as its manual sync path for local installs, so putting the vault in a git repo needs no extra tooling. The gaps are AGPL licensing, which matters only if you redistribute or modify it as a network service, the startup-latency and Windows launcher issues, and the indexer rewriting frontmatter.
- The official MCP memory server is the minimal baseline. It is explicit, keyless and dependency-light, but a single JSONL file is git-diffable only line by line, is not human-friendly markdown, and has no ranked search. It suits small graphs.
- Mem0, Graphiti/Zep, claude-mem and (by default) mcp-memory-service conflict with "only store what I explicitly choose" and "private". They are built around automatic extraction, and their default configs send content to a cloud LLM.
- A custom Python SQLite+FTS5 server would essentially re-implement Basic Memory's core (markdown as source of truth, SQLite FTS index, MCP tools). Building it makes sense mainly to avoid AGPL, cut startup overhead, or enforce a stricter capture schema (prompts / decisions / preferences / lessons).

### Gaps
- Whether Basic Memory's vector search uses sqlite-vec or another extension, and its exact RAM footprint, were not verified.
- No official Mem0 deprecation announcement for OpenMemory was found. The monorepo removal commit is verified, but the "May 2026 deprecation" date comes only from third-party sites.
- Serena's license shows as NOASSERTION in the GitHub API; the actual license text was not checked.
- Memorix's and seamless's storage internals were not verified beyond their repo descriptions.

## 2. Which store memory as human-readable markdown versionable in git directly?

### Takeaway
Basic Memory, Serena memories, and the small projects mnemonic, engram, seamless and (reportedly) credp/memory-mcp store plain markdown that can live directly in a git repo. The official server uses a single JSONL file. Mem0, Graphiti, claude-mem, mcp-memory-service and Letta use databases.

### Cited Findings
- Basic Memory: markdown with frontmatter is the source of truth; the SQLite index is derived; git is listed as a sync option. — [README](https://github.com/basicmachines-co/basic-memory)
- Serena: plain markdown in `.serena/memories/` and `~/.serena/memories/global/`; the docs recommend git for the global folder. — [Serena docs](https://oraios.github.io/serena/02-usage/045_memories.html)
- mnemonic: "plain markdown + JSON files, synced via git. No database." — [GitHub](https://github.com/danielmarbach/mnemonic)
- engram: "git-backed markdown vault". — [GitHub](https://github.com/rwnalds/engram)
- Official memory server: JSONL file, whole-file atomic rewrite on each write. — [README](https://github.com/modelcontextprotocol/servers/blob/main/src/memory/README.md)
- claude-mem: SQLite plus Chroma. — [README](https://github.com/thedotmack/claude-mem). mcp-memory-service: SQLite-vec. — [README](https://github.com/doobidoo/mcp-memory-service). Graphiti: Neo4j, FalkorDB, Neptune or Relate. — [README](https://github.com/getzep/graphiti)

### Inferences
- With Basic Memory or Serena, the "backup brain is a git repo" model works as follows: put the vault/memories folder in a repo, and the derived index (Basic Memory's SQLite DB) stays outside it or is gitignored.
- The JSONL file of the official server can be committed, but whole-file rewrites and one-line-per-entity records make diffs and merges across machines less pleasant than per-note markdown files.

### Gaps
- Where Basic Memory keeps its SQLite index (inside the vault or in a separate config dir) was not checked.

## 3. Setup effort and resource needs on Windows 11 (16 GB RAM, RTX 4050 6 GB, Python 3.13)

### Takeaway
Lightweight options are Basic Memory (`uv tool install`, about 2 minutes, local CPU embeddings), the official server (`npx`) and Serena (`uvx`). Heavy options are Graphiti (Docker plus a graph DB plus an LLM) and self-hosted Mem0 (Docker Compose). claude-mem is moderate: Bun worker, hooks, LLM provider and sign-in.

### Cited Findings
- Basic Memory: "2 minutes", Python via `uv`; local FastEmbed embeddings and reranker; optional first-run model download for the reranker. — [README](https://github.com/basicmachines-co/basic-memory). Windows issues: Smart App Control blocking the unsigned launcher, and MCP startup slow enough to hit client connect timeouts. — [issues](https://github.com/basicmachines-co/basic-memory/issues)
- Official server: Node `npx`; on Windows wrap it in `cmd /c`; you must set `MEMORY_FILE_PATH` to a dir that exists. — [README](https://github.com/modelcontextprotocol/servers/blob/main/src/memory/README.md)
- Graphiti MCP: Docker and Docker Compose plus an OpenAI (or other) API key; FalkorDB is bundled in the container. — [mcp_server README](https://github.com/getzep/graphiti/tree/main/mcp_server)
- Mem0 self-hosted: `cd server && docker compose up -d`; an LLM is required. — [mem0 README](https://github.com/mem0ai/mem0)
- claude-mem: Bun (auto-installed), uv, bundled SQLite; Windows launcher in `%LOCALAPPDATA%`; `npx claude-mem doctor` for diagnostics. — [README](https://github.com/thedotmack/claude-mem)
- mcp-memory-service: pip with the `[sqlite]` extra for the local ONNX model; without it, search falls back to hash embeddings. — [README](https://github.com/doobidoo/mcp-memory-service)

### Inferences
- On this laptop, any of the lightweight options runs comfortably. CPU-only FastEmbed/ONNX embedding of personal-scale notes (thousands of notes) needs no GPU.
- Graphiti or Mem0 with a local LLM (Ollama) to avoid cloud calls would be constrained by 6 GB VRAM: small models only, and extraction quality for structured output is likely to degrade. This is an inference; it was not benchmarked.
- Python 3.13 matters less than it seems, because `uv tool install`/`uvx` manage their own interpreter.

### Gaps
- No measured RAM or CPU figures for any of these servers on Windows were found.

## 4. Known limitations, privacy concerns, community sentiment

### Takeaway
The main privacy risk is LLM-based extraction. Mem0, Graphiti and claude-mem send captured content to an LLM, cloud by default. Basic Memory and the official server send nothing anywhere unless you opt into cloud or hosted reranking. In secondary sources, Basic Memory is seen as the simple, git-friendly choice, Mem0 as the mature app-level API, and claude-mem as powerful but costly and automatic.

### Cited Findings
- Mem0 defaults to OpenAI for extraction and embeddings. — [mem0 README](https://github.com/mem0ai/mem0). Graphiti defaults to OpenAI. — [graphiti README](https://github.com/getzep/graphiti). The Graphiti MCP server has no authentication and its example compose files use default DB credentials. — [graphiti README / mcp_server README](https://github.com/getzep/graphiti)
- claude-mem routes all tool activity through an observer LLM (its hosted observer, OpenRouter/Gemini, or the Anthropic plan) and requires a sign-in to claude-mem during install. — [README](https://github.com/thedotmack/claude-mem)
- Basic Memory local mode is "air-gapped friendly". The hosted reranker via LiteLLM is opt-in. Its README pushes the paid cloud heavily, but the local version is the same engine. — [README](https://github.com/basicmachines-co/basic-memory)
- Official server limits: linear whole-file rewrite cost, the npx-cache data-loss footgun if the path is unset, and unsafe locking on network filesystems. — [README](https://github.com/modelcontextprotocol/servers/blob/main/src/memory/README.md)
- Serena memories have no search beyond name lookup and grep, and onboarding auto-writes memories unless disabled. — [Serena docs](https://oraios.github.io/serena/02-usage/045_memories.html)
- Sentiment (secondary): "Basic Memory is the simplest option and that's its strength… markdown files that you can read, edit, and version control"; Mem0 is the "most mature cloud-hosted"; claude-mem's LLM compression is "high quality but expensive at scale". — [libhunt roundup](https://www.libhunt.com/posts/1511025-best-mcp-memory-servers-for-teams-in-2026-context-cloud-vs-mem0-vs-basic-memory-vs-claude-mem-vs-mempalace); [dev.to comparison](https://dev.to/vainamoinen/vainamoinen-vs-mempalace-vs-claude-mem-a-source-code-level-comparison-of-ai-agent-memory-systems-4bk4)
- A dev.to post argues that Mem0, Graphiti and Cognee "don't quite solve shared decision memory for Claude Code". It was not read in full. — [dev.to](https://dev.to/kgaidev/why-mem0-graphiti-and-cognee-dont-quite-solve-shared-decision-memory-for-claude-code-3g7g)

### Inferences
- Stale or abandoned projects to flag: OpenMemory (removed July 2026), mem0-mcp (archived March 2026), and the Letta V1 server (retired; replaced by letta-code, which is a harness rather than a memory MCP server). Mem0's last tagged release was 2026-09-25, though commits continue.
- claude-mem's very high star count (122k) reflects popularity for automatic Claude Code session memory, which is the opposite of the explicit-only requirement.

### Gaps
- No primary Reddit or HN threads were retrieved; all sentiment above is from blogs and comparison sites, some written by competing vendors.
- No independent benchmark relevant to explicit-capture personal memory was found. The LongMemEval figures cited in the comparisons come from vendors.
