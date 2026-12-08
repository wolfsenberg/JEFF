# Make markdown files the brain, not a database

Yes, there is a better approach. Do not build a custom SQLite+FTS5 database and MCP server first. Instead, **make a private git repo of plain markdown files the single source of truth**. Each memory is one small file with a `type` field (prompt, decision, preference, lesson). Capture works through one shared skill, `/fly-log`, which both Claude Code and Codex can load, because both follow the same Agent Skills standard. Recall works through the agents' own global instruction files (`~/.claude/CLAUDE.md` and `~/.codex/AGENTS.md`) plus normal grep. Every note you approve becomes one commit on `main` with your own email and the current time, and that is exactly what GitHub counts as a contribution. This gives you most of what the current PROJECT JEFF plan promises with much less code. It also stays readable in VS Code, has no lock-in, and fixes a hidden risk in the old plan: a database file cannot be reviewed or diffed in git, so "approval-gated sync" of a database is weak. A search index is still useful later, but it should be built from the markdown files and kept out of git, not used as the main store. If you need ranked or fuzzy search later, Basic Memory (AGPL-3.0) is the closest ready-made tool, and AGPL does not stop personal local use. The fruit-fly simulator has no job in memory or recall. Treat it as a separate learning project in its own repo, where it can produce real commits of its own.

## The current plan rebuilds a tool that already exists

The core of the JEFF plan is a Python server that stores notes in SQLite, searches them with FTS5, and exposes them to agents over MCP. The research shows that this is almost exactly what **Basic Memory** already does: markdown files on disk are the source of truth, a local SQLite index sits on top, search is hybrid full-text plus local FastEmbed vectors, and there are MCP tools for write, read, search and context. It needs no LLM key and no Docker, and it calls itself "air-gapped friendly" ([Basic Memory README](https://github.com/basicmachines-co/basic-memory)). Its README documents setup for both Claude Code (`claude mcp add basic-memory -- uvx basic-memory mcp`) and Codex CLI (`[mcp_servers.basic-memory]` in `~/.codex/config.toml`). It names git as the manual sync method for local installs, and it is active: **v1.1.0 shipped on 2026-12-06** ([Basic Memory README](https://github.com/basicmachines-co/basic-memory)).

The other popular memory systems are a worse fit for your rule of "store only what I choose." **Mem0 "requires an LLM to function"** and uses OpenAI models for extraction by default ([mem0 README](https://github.com/mem0ai/mem0)). Its OpenMemory app was removed from the monorepo in July 2026, and the mem0-mcp repo is archived ([mem0 commits](https://github.com/mem0ai/mem0/commits/main/openmemory); [mem0-mcp](https://github.com/mem0ai/mem0-mcp)). **Graphiti** needs a graph database and an LLM, and its MCP server runs in Docker with "no authentication" ([graphiti mcp_server README](https://github.com/getzep/graphiti/tree/main/mcp_server)). **claude-mem** is the most popular option, with about 122k stars, but it is built for the opposite job: hooks send every tool call to an "observer" LLM that writes memories automatically, and installing it requires a browser sign-in to its service ([claude-mem README](https://github.com/thedotmack/claude-mem)). **Letta** has moved its code into letta-code, which is a full agent harness, not a memory plugin ([letta README](https://github.com/letta-ai/letta)). The **official MCP memory server** is simple and needs no key, but it keeps everything in one JSONL file that is rewritten on every write and has no ranked search ([official memory README](https://github.com/modelcontextprotocol/servers/blob/main/src/memory/README.md)). **Serena** stores memories as plain markdown, but it "deliberately avoids built-in semantic or lexical retrieval," and memory is only a side feature of its coding toolkit ([Serena docs](https://oraios.github.io/serena/02-usage/045_memories.html)).

| Option | Storage | Needs LLM or Docker | Capture model | Fit for JEFF |
|---|---|---|---|---|
| Markdown repo + skills (recommended) | `.md` files in git | No | Explicit (`/fly-log`) | Best: simple, diffable, cross-agent |
| Basic Memory (AGPL-3.0) | `.md` files + SQLite index | No | Explicit by default | Best add-on when search is needed |
| Official MCP memory | One JSONL file | No | Explicit | OK for small graphs; poor git diffs |
| Serena memories | `.md` files | No | Explicit + auto onboarding | Weak search; coding tool first |
| claude-mem | SQLite + Chroma | Observer LLM | Automatic | Opposite of opt-in |
| Mem0 / Graphiti | DB / graph DB | Yes | Automatic LLM extraction | Too heavy, privacy cost |
| Claude auto memory / Codex memories | Agent-private folders | Built in | Automatic | Keep separate; not shared |

The table shows the main point. Projects that store markdown and capture only on request are simple. Projects that capture automatically need an LLM in the loop and send your text somewhere. Your requirement puts you in the first group. In that group, the custom SQLite server is the most work for the least gain.

Two honest warnings about Basic Memory on your machine. First, open issues include **Windows Smart App Control blocking its unsigned launcher** and **MCP startup slow enough to hit client timeouts** ([Basic Memory issues](https://github.com/basicmachines-co/basic-memory/issues)). Second, its indexer **writes a `permalink:` field into note frontmatter during sync**, which creates git diffs you did not write ([Basic Memory README](https://github.com/basicmachines-co/basic-memory)). That clashes with "every commit is meaningful." Both problems are why Basic Memory belongs in a later phase, not in the MVP. The research found no benchmark comparing grep, FTS and embeddings on personal note sets of a few hundred to a few thousand notes. Still, the Claude Code team reportedly chose agentic grep over a vector database for code because it was simpler and never stale ([Pragmatic Engineer](https://newsletter.pragmaticengineer.com/p/building-claude-code-with-boris-cherny?open=false)). At the size of your notes for the first year, grep over well-named files with clean frontmatter is enough.

On licenses: Basic Memory is AGPL-3.0, and running it locally for yourself, without changing it and offering it as a network service, puts no duties on you. The duties start if you modify it and let others use it over a network, or if you redistribute it. The research team did not have a lawyer check this, so treat it as a plain reading, not legal advice. The simplest way to stay clean is to install it with `uv tool install` and never copy its code into your own repo. The same rule applies to fly-brain (GPL-2.0): keep it in its own repo, and do not merge its code into JEFF's code. Then no GPL questions come up for your memory tools.

## Both agents already have every hook a backup brain needs

You do not need an MCP server to share memory between Claude Code and Codex, because both now support the same three building blocks: global instruction files, user-level skills, and hooks.

For **recall in Claude Code**, `~/.claude/CLAUDE.md` can import a file by absolute path with `@path` syntax. User-level imports load with **no approval prompt**, and the docs recommend this pattern for sharing personal instructions ([Claude Code memory docs](https://code.claude.com/docs/en/memory)). Imported files still use context, and the docs advise keeping each CLAUDE.md under 200 lines ([Claude Code memory docs](https://code.claude.com/docs/en/memory)). So import a short `INDEX.md` and `preferences.md`, not the whole brain. Claude's built-in **auto memory** is a different thing: Claude decides what to save, it is per project and machine-local, and only the first 200 lines or 25KB of its `MEMORY.md` load ([Claude Code memory docs](https://code.claude.com/docs/en/memory)). Do not point `autoMemoryDirectory` at your brain repo. That would mix automatic, unreviewed notes into your curated store.

For **recall in Codex**, the global file is `~/.codex/AGENTS.md`, with a **32 KiB combined default limit** ([Codex AGENTS.md guide](https://developers.openai.com/codex/guides/agents-md)). The research found no `@import` syntax for Codex, so either paste the index text into that file (generated by a script) or use a SessionStart hook that prints `INDEX.md`. Codex hooks support SessionStart and UserPromptSubmit, and on Windows they read from `%USERPROFILE%\.codex\hooks.json` ([Codex hooks docs](https://learn.chatgpt.com/docs/hooks)). Codex's own "memories" feature is off unless enabled, and when on, it is generated in the background ([Codex memories docs](https://learn.chatgpt.com/docs/customization/memories?surface=app)), so it is not explicit capture either.

For **capture**, a personal skill at `~/.claude/skills/fly-log/SKILL.md` with `disable-model-invocation: true` becomes a `/fly-log` command that **only you can trigger** in every project. It can take `$ARGUMENTS`, and `allowed-tools` can pre-approve the git commands it needs ([Claude Code skills docs](https://code.claude.com/docs/en/skills)). Do not use `context: fork` for this skill. A forked skill runs in a subagent that cannot see the conversation history, so it could not summarize the decision you just made ([Claude Code skills docs](https://code.claude.com/docs/en/skills)). Codex reads user skills from `$HOME/.agents/skills`, triggers them explicitly with `$skill-name` or `/skills`, and lets you block automatic use with `policy.allow_implicit_invocation: false` in `agents/openai.yaml` ([Codex skills docs](https://learn.chatgpt.com/docs/build-skills)). Codex custom prompts are deprecated in favor of skills ([Codex custom prompts](https://developers.openai.com/codex/custom-prompts)). So one `SKILL.md` body can serve both agents, installed in two folders. The research did not test whether Codex ignores Claude-only frontmatter keys, so check that on day one.

There is also a **zero-token fast path**. A UserPromptSubmit hook gets the typed `prompt` and can block the turn with exit code 2 ([Claude Code hooks docs](https://code.claude.com/docs/en/hooks)). A small script can catch prompts that start with a marker such as `#jeff`, append the text to `inbox.md`, and block the prompt, so no model call is spent. Codex's UserPromptSubmit has the same `prompt` field and the same exit-2 block ([Codex hooks docs](https://learn.chatgpt.com/docs/hooks)), so one script serves both agents. On Windows, Claude Code hooks can run PowerShell, for example with `powershell.exe -NoProfile -ExecutionPolicy Bypass -File ...` ([Claude Code hooks docs](https://code.claude.com/docs/en/hooks)).

An MCP server becomes worth building or installing when one of three things happens: `INDEX.md` grows too big for the context budget, you need fuzzy or ranked search, or you add a client with no skills or file access (Claude Desktop, for example). At that point, add Basic Memory in read-only mode (`BASIC_MEMORY_READ_ONLY=true` hides its write tools; [Basic Memory README](https://github.com/basicmachines-co/basic-memory)) over the same folder. Writes stay with `/fly-log` and git, and search comes from the index. Read-only mode also stops the agent from editing notes without your approval. Only if Basic Memory's Windows problems block you is your own small FTS5 server justified. Even then, build the index from the markdown files, store it outside the repo, and never treat it as the original copy. Simon Willison's TIL project builds an FTS index from markdown files with the porter stemmer in exactly this way ([simonwillison.net](https://simonwillison.net/2020/Apr/20/self-rewriting-readme/)).

## GitHub counts only commits on main, by your email, in a non-fork repo

GitHub's current rules are strict and easy to satisfy honestly. A commit counts only if **all three** of these hold: the author email is linked to your account, the repo is standalone (not a fork), and the commit is on the **default branch or `gh-pages`**. You must also have some relationship to the repo, such as being the owner or a collaborator ([Profile contributions reference](https://docs.github.com/en/account-and-profile/reference/profile-contributions-reference)). Commits on other branches count only after they are merged into the default branch. Contributions can take **up to 24 hours** to appear ([Why are my contributions not showing up?](https://docs.github.com/en/account-and-profile/setting-up-and-managing-your-github-profile/managing-contribution-settings-on-your-profile/why-are-my-contributions-not-showing-up-on-my-profile)). The profile uses the **author date**, not the committer date ([Profile contributions reference](https://docs.github.com/en/account-and-profile/reference/profile-contributions-reference)). Because of that, backdating is technically possible, and GitHub does not stop it. Your own tooling has to refuse it. One point is unclear in GitHub's docs: one page says contributions use UTC ([Contributions on your profile](https://docs.github.com/en/account-and-profile/concepts/contributions-on-your-profile)), while the reference page says the time zone in the commit timestamp is used. A commit made close to midnight can therefore land on either day.

Private repos follow the same rules but are **hidden by default**. If you turn on Contribution settings, then Private contributions, people without access see only **anonymized daily counts** ([Manage visibility settings](https://docs.github.com/en/account-and-profile/how-tos/contribution-settings/manage-visibility-settings-for-private-contributions-and-achievements)). That is honest, but it has no portfolio value, because nobody can click a green square and see real work.

Automation needs care. Attribution follows the author email, so commits authored by `github-actions[bot]` do not count for you, while a script that commits with *your* email does count ([Why are my contributions not showing up?](https://docs.github.com/en/account-and-profile/setting-up-and-managing-your-github-profile/managing-contribution-settings-on-your-profile/why-are-my-contributions-not-showing-up-on-my-profile)). No GitHub page says this about the bot directly; it follows from the email rule. GitHub's Acceptable Use Policies ban "automated excessive bulk activity" and "automated inauthentic activity" ([GitHub Acceptable Use Policies](https://docs.github.com/en/site-policy/acceptable-use-policies/github-acceptable-use-policies)). The research found no enforcement case against graph padding in a user's own repos, and padding tools such as gitfiti (about 8.3K stars) stay hosted ([HackerNoon](https://hackernoon.com/developers-are-gaming-their-github-profiles)). The real risk is reputation, not a ban. One reply in a GitHub community thread put it this way: "A green wall looks nice, but it's better to automate something useful" ([GitHub Community #170848](https://github.com/orgs/community/discussions/170848)). Hiring advice points the same way: pinned repos with clear READMEs, working demos and sensible commit history matter more than the colors ([Instahyre checklist](https://resources.instahyre.com/blog/github-profile-checklist/)). No real survey of recruiters was found, so the graph's weight in hiring is opinion, not data.

This leads to a **two-repo design**. Keep `jeff-journal` **private**: it holds raw prompts, preferences and project decisions, and its commits show as anonymized green squares. Add a second, **public** `til` repo for cleaned-up lessons that are safe to publish. This is the proven pattern of jbranchaud/til (**1,931 TILs**, about 14.2k stars, one markdown file per TIL in topic folders) and simonw/til ([jbranchaud/til](https://github.com/jbranchaud/til); [simonwillison.net](https://simonwillison.net/2020/Apr/20/self-rewriting-readme/)). Moving a lesson from the private brain to the public TIL repo is a real act of writing, so it is a real commit. Real projects and pull requests to other people's repos also count, and reviewers value them more ([Profile contributions reference](https://docs.github.com/en/account-and-profile/reference/profile-contributions-reference)).

Privacy needs a local guard. GitHub's free push protection **only blocks secrets pushed to public repos**, and repo-level protection needs the paid GitHub Secret Protection ([About push protection](https://docs.github.com/en/code-security/secret-scanning/introduction/about-push-protection)). So run gitleaks as a pre-commit hook. Note that gitleaks is now "feature complete" and receives only security patches ([gitleaks README](https://github.com/gitleaks/gitleaks)). This matters most for "prompt" notes, where an API key pasted into a chat can slip into a saved prompt.

## The recommended design for this Windows laptop

Your hardware is more than enough. Nothing in this design needs the GPU. Python 3.13 is fine, and if you later add Basic Memory (which asks for Python 3.12+), `uv` manages its own interpreter. Running Mem0 or Graphiti with a local LLM to avoid cloud calls would be limited by 6 GB of VRAM. The research did not benchmark this, but small models tend to produce weaker structured output, which is one more reason to avoid LLM-extraction systems here.

**Layout.** Use paths with no spaces, because CLAUDE.md imports need spaces escaped and quoted paths are not imported ([Claude Code memory docs](https://code.claude.com/docs/en/memory)).

```text
D:/JEFF/jeff-journal/            private GitHub repo, branch main
  INDEX.md                       one line per note, keep under ~150 lines
  preferences.md                 short, always-loaded preferences
  inbox.md                       raw #jeff captures from the hook
  notes/2026-12-08-use-uv-for-python.md
  tools/build_index.py           regenerates INDEX.md + Codex AGENTS block
  tools/quick_capture.ps1        UserPromptSubmit hook script
  .pre-commit-config.yaml        gitleaks + frontmatter check
  .gitignore                     *.db, private/, .index/
D:/JEFF/til/                     public GitHub repo for safe lessons
D:/JEFF/fly-brain-lab/           separate repo, GPL-2.0 code stays here
~/.claude/CLAUDE.md              @D:/JEFF/jeff-journal/INDEX.md
                                 @D:/JEFF/jeff-journal/preferences.md
~/.claude/skills/fly-log/SKILL.md      capture, user-only
~/.claude/skills/jeff-recall/SKILL.md  grep + read notes, model may call it
~/.agents/skills/fly-log/              same SKILL.md + agents/openai.yaml
~/.agents/skills/jeff-recall/
~/.codex/AGENTS.md               generated block with INDEX + preferences
```

**Note format.** Each note uses small, portable frontmatter. The `status` and `supersedes` fields come from MADR, the common format for decision records ([MADR](https://adr.github.io/madr/)):

```yaml
---
title: Use uv instead of pip for new Python projects
type: decision      # prompt | decision | preference | lesson
tags: [python, tooling]
scope: global       # or a project name
date: 2026-12-08
source: claude-code # or codex
status: accepted    # proposed | accepted | deprecated | superseded
supersedes:
---
```

**The `/fly-log` skill** tells the agent to: (1) take `$ARGUMENTS` or ask what to save, (2) write a draft note from the current conversation, (3) show the draft and wait for your "yes," (4) write the file, add one line to `INDEX.md`, run `tools/build_index.py`, and then (5) run `git -C D:/JEFF/jeff-journal add -A` and `git commit -m "<type>: <title>"`. In Claude Code, use the frontmatter `disable-model-invocation: true` and `allowed-tools: Bash(git -C D:/JEFF/jeff-journal *) Write Edit`. In Codex, use `agents/openai.yaml` with `policy.allow_implicit_invocation: false`. Keep the push as a separate, visible step, either `git push` by hand or a final "push now?" question. That is your approval gate, and it is better than the old plan's gate because you approve a readable diff, not a database row.

**Commit rules**, enforced by the skill and the hooks: one commit per approved note; never `--allow-empty`; never set `GIT_AUTHOR_DATE` or `--date` (a pre-commit hook can reject the commit if `GIT_AUTHOR_DATE` is set); always commit on `main`; author email set to your verified GitHub address or your `ID+username@users.noreply.github.com` address. If a note describes an old decision, put the original date in the frontmatter, not in git. Do not let a GitHub Action commit to the brain repo under your name. If an Action adds an index or digest, it must commit as the bot, or better, only check the notes (lint plus gitleaks) and commit nothing, so you never have to pull bot commits before your next note.

## The fruit-fly simulator belongs in a separate lab

The research team did not study eonsystemspbc/fly-brain itself, so this section rests on the project goals, not on facts about that code. A connectome simulator models a fly's neurons. It has no role in storing, searching or recalling your prompts and decisions. Wiring it into the memory path would add a heavy GPL-2.0 dependency, GPU and RAM load, and failure points to a tool that must be boring and reliable. The "fly" names (`/fly-log`) can stay as branding. The simulator itself fits in one honest place: as a **separate learning project** in `D:/JEFF/fly-brain-lab/`, its own repo with its GPL-2.0 license kept intact. There, real experiments, notebooks and write-ups produce real commits. When you learn something there, `/fly-log` it as a lesson, and later publish the clean version to the public `til` repo. That way the simulator feeds the brain and the graph with real content, without being part of the memory system.

**MVP steps, about one evening of work:**

```powershell
# 1. Repo and identity
mkdir D:\JEFF\jeff-journal; cd D:\JEFF\jeff-journal; git init -b main
git config user.email "<ID>+<username>@users.noreply.github.com"
gh repo create jeff-journal --private --source . --remote origin
# 2. Secret guard
uv tool install pre-commit; pre-commit install   # after writing .pre-commit-config.yaml (gitleaks)
# 3. Recall in Claude Code: add two @import lines to ~/.claude/CLAUDE.md
# 4. Capture: write ~/.claude/skills/fly-log/SKILL.md, then copy it to ~/.agents/skills/fly-log/
#    (or: cmd /c mklink /J %USERPROFILE%\.agents\skills\fly-log %USERPROFILE%\.claude\skills\fly-log)
# 5. Recall in Codex: build_index.py writes INDEX + preferences into ~/.codex/AGENTS.md
# 6. Test: /fly-log in Claude, $fly-log in Codex, check git log, push, wait up to 24 h for the square
# 7. Profile: Contribution settings -> Private contributions ON
```

After two to four weeks of real use, add things in this order and only when you feel the need: the `#jeff` quick-capture hook, the public `til` repo, a GitHub Action that only lints and scans, and then Basic Memory in read-only mode (or your own small FTS5 index built from the files) once grep stops finding things.

## Conclusion

The old plan put the database at the center and git at the edge. Turn this around: git and markdown are the brain, and any index is a disposable cache. This one change solves three problems at once. Notes become reviewable before they sync, the same files work in every agent and editor, and each GitHub square stands for a note you can open and read. The hardest part of the project is not storage or search. It is the habit of saving one real decision or lesson on days when you actually have one. So design the skill to make that step fast and the approval step clear, and accept gray days. A graph with gaps that is backed by real notes holds up when someone clicks on it. A solid green wall of empty commits does not.

Two things are still unverified and should be tested in the first week: whether Codex ignores Claude-only skill frontmatter, and which day GitHub assigns to commits made near midnight. Neither changes the design, but both affect small details of the setup.
