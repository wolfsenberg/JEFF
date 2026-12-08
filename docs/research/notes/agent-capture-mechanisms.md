# Capture and recall mechanisms in Claude Code and OpenAI Codex CLI for a cross-agent personal memory

Research date: 2026-12-08. Sources are mainly official docs (code.claude.com, learn.chatgpt.com / developers.openai.com, which now redirect to learn.chatgpt.com, geminicli.com, cursor.com). Version numbers quoted are from the docs pages as fetched. Long doc pages (hooks, MCP) were only partly read, and the gaps say which parts.

## 1. Claude Code built-in memory: CLAUDE.md hierarchy, imports, auto memory, /memory

### Takeaway
CLAUDE.md files are the instructions you write. They load in full every session, so they are the deterministic recall path. `~/.claude/CLAUDE.md` can `@import` an absolute path, such as a file in an external git repo, with no approval prompt, because user-scope imports are trusted. Auto memory is separate: Claude writes it to `~/.claude/projects/<project>/memory/` with a `MEMORY.md` index (first 200 lines or 25KB loaded). It is per repository and machine-local, but `autoMemoryDirectory` can point it at any absolute path.

### Cited Findings
- Locations: managed (org) CLAUDE.md; user `~/.claude/CLAUDE.md` (all projects, only you); project `./CLAUDE.md` or `./.claude/CLAUDE.md` (team, via git); local `./CLAUDE.local.md` (personal, gitignored). — [Claude Code memory docs](https://code.claude.com/docs/en/memory)
- CLAUDE.md and CLAUDE.local.md files in the working directory and every directory above it load at launch. Files in subdirectories load on demand. All are concatenated, not overridden, ordered from the filesystem root to the cwd. — [memory docs](https://code.claude.com/docs/en/memory)
- Imports: `@path/to/import` syntax. Relative and absolute paths are allowed, and relative paths resolve against the importing file. Recursive imports go to a maximum depth of four hops. Spaces in a path must be backslash-escaped, and a quoted path is not imported. Imports inside code spans and fenced blocks are ignored. — [memory docs](https://code.claude.com/docs/en/memory)
- Imports help you organize but don't reduce context cost: imported files load with the CLAUDE.md that imports them. The guidance is to keep each CLAUDE.md under 200 lines. A CLAUDE.md over 4 MiB is skipped. — [memory docs](https://code.claude.com/docs/en/memory)
- External imports: an import in a project-level file that resolves outside the working directory triggers a one-time approval dialog per project. User-scope files (`~/.claude/CLAUDE.md`, `~/.claude/rules/`) load their imports without the dialog, except in Cowork desktop sessions, which skip user-scope imports outside the working directory. — [memory docs](https://code.claude.com/docs/en/memory)
- The docs explicitly recommend importing a file from your home directory to share personal instructions across worktrees. — [memory docs](https://code.claude.com/docs/en/memory)
- `~/.claude/rules/` holds user-level rules that apply to every project without the approval prompt. A symlinked rule pointing outside the cwd is treated like an external import. — [memory docs](https://code.claude.com/docs/en/memory)
- AGENTS.md: since v2.1.277, Claude Code reads AGENTS.md as project instructions when no CLAUDE.md or CLAUDE.local.md exists in the cwd or above (default `claude-md-or-agents-md`). A setting `claude-md-and-agents-md` loads both. `@AGENTS.md` inside CLAUDE.md works on all versions. On Windows, use the import rather than a symlink. `~/.claude/CLAUDE.md` does not count as a CLAUDE.md for this check and keeps loading alongside AGENTS.md. — [memory docs](https://code.claude.com/docs/en/memory)
- `/import` copies another agent's config (AGENTS.md, MCP servers, commands, subagents, skills) into Claude Code once. — [memory docs](https://code.claude.com/docs/en/memory)
- Auto memory saves four note types, recorded in frontmatter `type`: `user`, `feedback`, `project`, `reference`. It skips anything derivable from the code or already in CLAUDE.md. Claude decides what to save, and not every session saves something. — [memory docs](https://code.claude.com/docs/en/memory)
- Auto memory is on by default in local sessions. Toggle it via `/memory` (saves `autoMemoryEnabled` in `~/.claude/settings.json`), set it per project, or disable it with `CLAUDE_CODE_DISABLE_AUTO_MEMORY=1`. — [memory docs](https://code.claude.com/docs/en/memory)
- Storage is `~/.claude/projects/<project>/memory/`, derived from the git repo, so worktrees share it. It contains a `MEMORY.md` index (one line per memory) plus topic files. It is machine-local and not shared across machines. Memory files are excluded from the `cleanupPeriodDays` transcript sweep. — [memory docs](https://code.claude.com/docs/en/memory)
- `autoMemoryDirectory` in settings.json (any scope; absolute path or `~/`) relocates auto memory. In project settings it is subject to workspace trust. `CLAUDE_CODE_PROJECT_DIR_NAME` plus `CLAUDE_CONFIG_DIR` (v2.1.234+) can make projects share one directory. — [memory docs](https://code.claude.com/docs/en/memory)
- The first 200 lines or 25KB of MEMORY.md load at session start. Writing past the limit succeeds, but Claude gets an error telling it to rewrite the index. — [memory docs](https://code.claude.com/docs/en/memory)
- Subagents can keep their own auto memory. — [memory docs](https://code.claude.com/docs/en/memory)

### Inferences
- A `~/.claude/CLAUDE.md` line such as `@D:/brain/INDEX.md` (escape spaces) would pull a curated index from an external git repo into every Claude Code session with no prompt. This is the cheapest recall path.
- Setting user-level `autoMemoryDirectory` to a folder inside the git brain repo would make auto memory land in the repo. But it would merge all projects' memories into one directory, because the setting is a fixed path, and auto memory stays automatic and Claude-curated rather than explicit opt-in. Better to keep it separate, or to disable it if the user wants only explicit captures.
- Auto memory's format (frontmatter `type`, a one-line-per-entry index, topic files) is a good template for the brain repo's own layout.

### Gaps
- Whether `autoMemoryDirectory` supports per-project subfolders or variables was not documented on the page.
- Whether `~/.claude/CLAUDE.md` imports from another drive (e.g. `D:/`) behave identically on Windows was not explicitly tested or documented, though absolute paths are allowed.

## 2. Claude Code skills, slash commands, plugins, MCP registration

### Takeaway
A personal skill at `~/.claude/skills/fly-log/SKILL.md` with `disable-model-invocation: true` is exactly a user-only `/fly-log` command available in every project. It can take `$ARGUMENTS`, run shell via `` !`cmd` ``, and instruct Claude to write a markdown note into the brain repo. Custom commands (`.claude/commands/`) are merged into skills. MCP servers can be registered at user scope (`claude mcp add --scope user`, stored in `~/.claude.json`).

### Cited Findings
- Skill locations: enterprise; personal `~/.claude/skills/<name>/SKILL.md` (all projects); project `.claude/skills/<name>/SKILL.md`; nested; `--add-dir`; plugin `<plugin>/skills/<name>/SKILL.md` (invoked as `/plugin-name:skill-name`); claude.ai-account skills. Directories are watched live, and `/reload-skills` reloads them. — [Claude Code skills docs](https://code.claude.com/docs/en/skills)
- Claude Code skills follow the Agent Skills open standard (agentskills.io) and add extensions to it. — [skills docs](https://code.claude.com/docs/en/skills)
- Custom commands are now part of skills. `.claude/commands/deploy.md` still works, or it can move to `.claude/skills/deploy/SKILL.md` and stay `/deploy`. — [skills docs](https://code.claude.com/docs/en/skills)
- Frontmatter fields: `name`, `description` (with `when_to_use`, truncated at 1,536 chars combined), `argument-hint`, `arguments`, `disable-model-invocation` (true means only the user can invoke), `user-invocable` (false hides it from the `/` menu), `allowed-tools`, `disallowed-tools`, `model`, `effort`, `context: fork`, `agent`, `background`, `hooks`, `paths`, `shell` (`bash` or `powershell`), `metadata`, `license`, `compatibility`. Only the spec fields (`name`, `description`, `license`, `compatibility`, `metadata`, `allowed-tools`) are accepted by claude.ai or the Skills API. — [skills docs](https://code.claude.com/docs/en/skills)
- Substitutions: `$ARGUMENTS`, `$N`, named args, `${CLAUDE_SESSION_ID}`, `${CLAUDE_SKILL_DIR}`, `${CLAUDE_PROJECT_DIR}`. — [skills docs](https://code.claude.com/docs/en/skills)
- Dynamic context: `` !`cmd` `` (or a ```` ```! ```` block) runs before the skill is sent, and its output is inlined. A non-zero exit aborts the invocation, so use `|| true`. It can be disabled with `disableSkillShellExecution`. — [skills docs](https://code.claude.com/docs/en/skills)
- `allowed-tools` grants tools without permission prompts while the skill is active, e.g. `Bash(git push *)`. — [skills docs](https://code.claude.com/docs/en/skills)
- `context: fork` runs the skill in a subagent that doesn't see conversation history. — [skills docs](https://code.claude.com/docs/en/skills)
- Keep SKILL.md under 500 lines. After compaction, each skill retains up to 5,000 tokens (25,000 combined). — [skills docs](https://code.claude.com/docs/en/skills)
- MCP scopes: local (default; `~/.claude.json` under the project path), project (`.mcp.json`, committed, needs approval), user (`~/.claude.json`, all projects). Precedence: local > project > user > plugin > claude.ai connectors. — [Claude Code MCP docs](https://code.claude.com/docs/en/mcp)
- Syntax: `claude mcp add --transport stdio <name> -- <cmd> [args]`, `claude mcp add --transport http <name> --scope user <url>`, `claude mcp add-json`. `${VAR}` expansion works in `.mcp.json`. — [MCP docs](https://code.claude.com/docs/en/mcp)

### Inferences
- `/fly-log` should NOT use `context: fork`, because a forked subagent can't see the conversation it is supposed to capture. It needs to run inline.
- For explicit capture, `disable-model-invocation: true` gives the opt-in guarantee: Claude never captures on its own.
- A companion `/fly-recall` (or a model-invocable `brain-recall` skill) can grep or read the brain repo. Making the recall skill model-invocable lets Claude pull memory when relevant, while capture stays user-only.
- A plugin is the packaging route if the user wants to bundle skill, hooks and MCP and install them on several machines. It is not needed for one user on one machine.

### Gaps
- The MCP docs sections on Windows `cmd /c npx` wrappers, MCP prompts as `/mcp__server__prompt` commands, and output limits were in the unread part of the page. From earlier knowledge (not re-verified here): MCP prompts appear as `/mcp__<server>__<prompt>` slash commands, and Windows stdio servers launched through npx need a `cmd /c` wrapper.
- Whether Claude Code also reads `~/.agents/skills/` (the path Codex uses) was not found in the docs. Assume it doesn't: keep two copies or link them.

## 3. Claude Code hooks: data available and opt-in capture

### Takeaway
Hooks receive `session_id`, `transcript_path` (JSONL) and `cwd` on stdin, and can run any script, including PowerShell on Windows. `UserPromptSubmit` or the newer `UserPromptExpansion` (with a matcher on the command name) can react to `/fly-log` specifically. A hook alone can't understand the conversation without parsing the transcript or using a `prompt`/`agent` hook type, so a skill is simpler for capture. Hooks fit recall better: `SessionStart` stdout or `additionalContext` injects context.

### Cited Findings
- The event list includes SessionStart, SessionEnd, Setup, UserPromptSubmit, UserPromptExpansion, Stop, StopFailure, PreToolUse, PermissionRequest, PostToolUse, PostToolBatch, PreSkillShellCommand, SubagentStart/Stop, InstructionsLoaded, ConfigChange, CwdChanged, FileChanged, PreCompact, PostCompact, Notification, and others. — [Claude Code hooks docs](https://code.claude.com/docs/en/hooks)
- Common input fields: `session_id`, `prompt_id`, `transcript_path` (may lag the current turn; use `last_assistant_message` on Stop), `cwd`, `scratchpad_dir` (v2.1.257+), `permission_mode`, `effort`, `hook_event_name`. — [hooks docs](https://code.claude.com/docs/en/hooks)
- UserPromptSubmit: no matcher, so it fires on every prompt. The input has `prompt` (pasted text expanded). Exit 2 or `decision: "block"` blocks the prompt. Stdout or `additionalContext` is added as context. Output also accepts `suppressOriginalPrompt`. The default timeout is 30s. — [hooks docs](https://code.claude.com/docs/en/hooks)
- UserPromptExpansion: fires when a typed command (skill or custom command, or MCP prompt) expands. The matcher runs against `command_name`. Input: `expansion_type`, `command_name`, `command_args`, `command_source`, `prompt`. It can block or add `additionalContext`. — [hooks docs](https://code.claude.com/docs/en/hooks)
- SessionStart: matcher/`source` is `startup|resume|clear|compact|fork`. Stdout or `additionalContext` is added to context. — [hooks docs](https://code.claude.com/docs/en/hooks)
- Stop: exit 2 or `decision: "block"` keeps Claude working. — [hooks docs](https://code.claude.com/docs/en/hooks)
- PreCompact: matcher `manual|auto`. Exit 2 blocks compaction, and stdout becomes instructions for the compaction summary. — [hooks docs](https://code.claude.com/docs/en/hooks)
- SessionEnd: reasons `clear`, `resume`, `logout`, `prompt_input_exit`, `other`. It can't block. Hooks share a 1.5s budget by default, up to 60s with a per-hook `timeout`. — [hooks docs](https://code.claude.com/docs/en/hooks)
- Hook types: `command`, `http`, `mcp_tool`, `prompt` (single-turn model evaluation), `agent` (experimental subagent with Read/Grep/Glob). Command hooks support `async`. — [hooks docs](https://code.claude.com/docs/en/hooks)
- Windows: `shell` is `bash` (Git Bash) or `powershell`, defaulting to powershell when Git Bash is absent. Exec form uses `args` and can't spawn `.cmd`/`.bat` shims directly. The example runs `powershell.exe -NoProfile -ExecutionPolicy Bypass -File ...`. `CLAUDE_CODE_GIT_BASH_PATH` points at Git Bash. — [hooks docs](https://code.claude.com/docs/en/hooks)
- Skills can declare `hooks` in frontmatter, scoped to the skill. — [skills docs](https://code.claude.com/docs/en/skills)

### Inferences
- Opt-in capture without a skill: a UserPromptSubmit hook that matches prompts starting with a marker (e.g. `#fly ...`), appends the text to the brain repo inbox, and blocks the prompt (exit 2) so no model turn is spent. This captures only the literal text the user typed and costs no tokens. It is a good fast path for "remember this preference: ...".
- Capturing decisions or lessons that need summarizing requires the model, so a skill is the right tool. A SessionEnd or PreCompact hook could append a reminder or dump the `transcript_path` to an inbox for later review. That is automatic rather than opt-in, so if used at all, gate it on a flag file the skill creates.
- SessionEnd's short default budget (1.5s) means any heavy work (git commit or push) should be backgrounded or set with a larger `timeout`.
- Recall via a SessionStart hook duplicates what a `~/.claude/CLAUDE.md` `@import` already does. The docs even advise removing SessionStart hooks that print AGENTS.md once native loading works. Prefer imports for Claude Code and use hooks only for dynamic content (e.g. "latest 10 entries").

### Gaps
- Exact input schemas for Stop, PreCompact and SessionEnd, and the hook-location section, were beyond the portion of the 300K-char page that was read. Known from the summary: Stop has `last_assistant_message` and `stop_hook_active`.

## 4. OpenAI Codex CLI: AGENTS.md, skills, MCP, custom prompts, hooks, memories

### Takeaway
Codex now has rough parity with Claude Code on every mechanism needed: global `~/.codex/AGENTS.md` (32 KiB combined cap), Agent-Skills-standard skills in `~/.agents/skills/` with explicit `$skill` or `/skills` invocation and an `allow_implicit_invocation: false` switch, MCP in `~/.codex/config.toml`, hooks (`hooks.json` or `[hooks]`) with Claude-like events and a trust review, and an automatic background "memories" feature. Custom prompts (`~/.codex/prompts/`) are deprecated in favor of skills.

### Cited Findings
- Global instructions: Codex checks `~/.codex/` (or `$CODEX_HOME`) for `AGENTS.override.md`, then `AGENTS.md`, and uses the first non-empty one. Project files walk from the repo root to the cwd, one file per directory (override > AGENTS.md > `project_doc_fallback_filenames`), concatenated so files closer to the cwd win. — [Codex AGENTS.md guide](https://developers.openai.com/codex/guides/agents-md)
- `project_doc_max_bytes` defaults to 32 KiB combined. Raise it in `~/.codex/config.toml`, e.g. `project_doc_max_bytes = 65536`. — [Codex AGENTS.md guide](https://developers.openai.com/codex/guides/agents-md)
- Skills locations: repo `.agents/skills` (cwd up to the repo root), user `$HOME/.agents/skills`, admin `/etc/codex/skills`, plus system (bundled `skill-creator`, `skill-installer`). — [Codex skills docs](https://learn.chatgpt.com/docs/build-skills)
- SKILL.md must include `name` and `description`, with optional `scripts/`, `references/`, `assets/`, `agents/openai.yaml`. Skills build on the agentskills.io open standard. — [Codex skills docs](https://learn.chatgpt.com/docs/build-skills)
- Explicit invocation in the CLI is `/skills` or a `$skill-name` mention. Implicit invocation happens when the description matches. `agents/openai.yaml` `policy.allow_implicit_invocation: false` disables implicit use while explicit `$skill` still works. `[[skills.config]] enabled = false` in config.toml disables a skill. — [Codex skills docs](https://learn.chatgpt.com/docs/build-skills)
- Custom prompts are deprecated in favor of skills. The old location was top-level `.md` files in `~/.codex/prompts/`. — [Codex custom prompts docs](https://developers.openai.com/codex/custom-prompts). Secondary sources say they broke or were removed around v0.117.0–0.118.0 (PR #16115). — [danielvaughan blog](https://codex.danielvaughan.com/2026/04/10/migrating-custom-prompts-to-skills/), [CSDN post](https://aicoding.csdn.net/6a23e33210ee7a33f278a46c.html) (unverified against release notes)
- MCP: `codex mcp add <name> --env K=V -- <cmd>`. The config is `[mcp_servers.<name>]` in `~/.codex/config.toml`, or project `.codex/config.toml` for trusted projects only. STDIO keys: `command`, `args`, `env`, `env_vars`, `cwd`. Streamable HTTP keys: `url`, `bearer_token_env_var`, `auth`, `http_headers`. Other keys: `startup_timeout_sec` (default 10), `tool_timeout_sec` (default 60), `enabled`, `required`, `enabled_tools`, `disabled_tools`, approval modes. — [Codex MCP docs](https://learn.chatgpt.com/docs/extend/mcp?surface=cli)
- Hooks events: PreToolUse, PermissionRequest, PostToolUse, PreCompact, PostCompact, UserPromptSubmit, SubagentStop, Stop, PreModelRequest, PostModelRequest, Interrupt, SessionStart, SubagentStart, SessionEnd. — [Codex hooks docs](https://learn.chatgpt.com/docs/hooks)
- Common input fields: `session_id`, `transcript_path` (nullable), `cwd`, `hook_event_name`, `model`, and `turn_id` on turn events. — [Codex hooks docs](https://learn.chatgpt.com/docs/hooks)
- UserPromptSubmit: input `prompt`, no matcher, blocks via `decision: "block"` or exit 2, and stdout is added as developer context. Stop has `stop_hook_active` and `last_assistant_message`. SessionEnd has reason (always `other`), a 1s default timeout (max 3), and is advisory. — [Codex hooks docs](https://learn.chatgpt.com/docs/hooks)
- Hook config: user `$CODEX_HOME/hooks.json` (Windows `%USERPROFILE%\.codex\hooks.json`), trusted project `.codex/hooks.json`, inline `[hooks]` in config.toml, plugin `hooks/hooks.json`, managed `requirements.toml`. Windows override: `commandWindows` / `command_windows`. Hooks are enabled by default (`[features] hooks = false` to disable). Non-managed hooks must be trusted via `/hooks` and are re-reviewed when their hash changes. — [Codex hooks docs](https://learn.chatgpt.com/docs/hooks)
- Memories: off unless `[features] memories = true`. `[memories]` keys: `generate_memories`, `use_memories`, `disable_on_external_context`, `min_rate_limit_remaining_percent`, `extract_model`, `consolidation_model`. Stored in `$CODEX_HOME/memories_v2/` (or the legacy `memories/` if present). Generated in the background from idle eligible chats, with secrets redacted. `/memories` in the CLI controls per-chat use. The page doesn't say whether explicit "remember this" saves are supported. — [Codex memories docs](https://learn.chatgpt.com/docs/customization/memories?surface=app). A third party says it was unavailable at launch in the EEA, UK and Switzerland — [mem0 blog](https://mem0.ai/library/coding-agents/how-memory-works-in-codex-cli) (unverified)

### Inferences
- Codex AGENTS.md has no documented `@import` syntax (none was found in the guide), so recall in Codex means either embedding the index text in `~/.codex/AGENTS.md` or adding an instruction such as "read D:/brain/INDEX.md at session start". The latter relies on the model following it. A SessionStart hook that `cat`s the index is the deterministic alternative.
- A single SKILL.md body can be shared by Claude Code (`~/.claude/skills/fly-log/`) and Codex (`~/.agents/skills/fly-log/`), since both follow agentskills.io. Claude-only frontmatter (`disable-model-invocation`) is presumably ignored by Codex, and Codex's opt-out lives in `agents/openai.yaml`. Use a junction, a copy, or a sync script on Windows, since symlinks need Developer Mode.
- Codex's automatic memories, like Claude's auto memory, are agent-private and automatic. Neither replaces an explicit, git-backed, cross-agent store.

### Gaps
- Whether Codex AGENTS.md supports any include or import syntax was not confirmed. None was found.
- Whether Codex exposes MCP prompts as slash commands was not mentioned on the MCP page.
- The exact Codex version that introduced hooks and memories was not captured.

## 5. Other agents (Cursor, Gemini CLI)

### Takeaway
Both support MCP and plain-markdown context files, so an MCP server or an AGENTS.md pointer reaches them too. Gemini CLI even has a built-in `save_memory` tool that appends to `~/.gemini/GEMINI.md`.

### Cited Findings
- Gemini CLI loads `GEMINI.md` by default. `context.fileName` in settings.json can list files such as `["AGENTS.md","GEMINI.md"]`. The legacy v1 key was `contextFileName`. — [Gemini CLI GEMINI.md docs](https://geminicli.com/docs/cli/gemini-md/), [configuration](https://geminicli.com/docs/cli/configuration)
- `save_memory` (arg `fact`) appends to `~/.gemini/GEMINI.md` under `## Gemini Added Memories`. `/memory show` and `/memory refresh` exist. — [Gemini memory tool docs](https://geminicli.com/docs/tools/memory)
- MCP servers go under `mcpServers` in `~/.gemini/settings.json` or `.gemini/settings.json`. — [Gemini CLI configuration](https://geminicli.com/docs/cli/configuration)
- Cursor: global MCP in `~/.cursor/mcp.json`, project MCP in `.cursor/mcp.json`. Rules go in `.cursor/rules/*.mdc`, User Rules are global, and AGENTS.md is supported. Project skills live in `.cursor/skills/<name>/SKILL.md`. — [Cursor MCP docs](https://cursor.com/docs/mcp), [Cursor rules docs](https://cursor.com/docs/rules). A third party says Cursor also reads `~/.cursor/skills` and `~/.agents/skills` (unverified). A 2025 forum report says the Cursor CLI ignored the global mcp.json — [Cursor forum](https://forum.cursor.com/t/cursor-cli-not-actually-an-mcp-client/127000)

### Inferences
- `~/.agents/skills/` is emerging as the cross-tool user skill path (Codex officially; Cursor per a secondary source). Claude Code's docs don't list it.

### Gaps
- Gemini CLI skills support was not researched.

## 6. Minimal cross-agent architecture

### Takeaway
The least-code design that works today is: one git repo of markdown notes, a small always-loaded `INDEX.md`, pointers from each agent's global instruction file, and one shared `fly-log` skill installed in each agent's user skills folder. Add a small MCP server only if you need structured search across many notes, or agents without skills support. Built-in auto memories (Claude, Codex) are automatic and agent-private, so they work alongside the repo but can't replace it.

### Cited Findings
- Recall path in Claude Code: `~/.claude/CLAUDE.md` `@import` of an absolute path loads without approval. — [memory docs](https://code.claude.com/docs/en/memory)
- Recall path in Codex: `~/.codex/AGENTS.md` is global, with a 32 KiB combined budget. — [Codex AGENTS.md guide](https://developers.openai.com/codex/guides/agents-md)
- Capture path: user-level skills in both agents, which both follow the Agent Skills standard. — [Claude skills](https://code.claude.com/docs/en/skills), [Codex skills](https://learn.chatgpt.com/docs/build-skills)
- Hook-based recall is possible in both via SessionStart stdout or additionalContext. — [Claude hooks](https://code.claude.com/docs/en/hooks), [Codex hooks](https://learn.chatgpt.com/docs/hooks)
- MCP at user scope is supported in both (`claude mcp add --scope user`, `~/.codex/config.toml`), and also in Gemini and Cursor. — [Claude MCP](https://code.claude.com/docs/en/mcp), [Codex MCP](https://learn.chatgpt.com/docs/extend/mcp?surface=cli)

### Inferences (proposed design; not verified end to end)
- **Repo layout:** `brain/INDEX.md` (one line per entry, kept under about 150 lines, mirroring the auto-memory MEMORY.md convention); `brain/entries/YYYY-MM-DD-slug.md` with frontmatter `type: prompt|decision|preference|lesson`, `source: claude-code|codex`, `project`, `tags`; `brain/preferences.md` (durable always-load preferences).
- **Capture (`/fly-log` in Claude, `$fly-log` or `/skills` in Codex):** one SKILL.md telling the agent to (1) take `$ARGUMENTS`, or ask what to capture, (2) draft the note from the current conversation, (3) show it for confirmation, (4) write the entry file, append a line to INDEX.md, then `git add`/`commit`. Claude frontmatter: `disable-model-invocation: true`, `allowed-tools: Bash(git -C D:/brain *) Write Edit`. Codex: `agents/openai.yaml` `policy.allow_implicit_invocation: false`. Install it at `~/.claude/skills/fly-log/` and `~/.agents/skills/fly-log/` (copy, or a directory junction via `mklink /J`, which needs no admin rights on Windows).
- **Zero-token quick capture (optional):** a UserPromptSubmit hook in both agents that catches prompts starting with a marker, appends them verbatim to `brain/inbox.md`, and blocks the turn. The same script serves both agents because their input JSON shares `prompt` and `cwd`.
- **Recall:** Claude uses `@D:/brain/INDEX.md` and `@D:/brain/preferences.md` in `~/.claude/CLAUDE.md`. Codex either pastes the same content into `~/.codex/AGENTS.md` (regenerated by the capture skill or a git hook) or uses a SessionStart hook that prints INDEX.md. On demand, a model-invocable `fly-recall` skill greps `brain/entries/` and reads matching files.
- **When an MCP server is worth it:** when INDEX.md outgrows the context budget, when you want semantic or full-text search, or when an agent has no skills (e.g. Claude Desktop). Then a tiny stdio server with `log_entry`, `search`, `get` over the same repo, registered once per agent at user scope, replaces both skills. It costs more code and maintenance (a runtime dependency, and Windows npx/cmd quirks), so start with skills plus the markdown repo.
- **Auto memory interplay:** leave Claude auto memory and Codex memories as they are for per-project learnings, or turn them off if they duplicate content. Don't point `autoMemoryDirectory` at the brain repo, because it would mix automatic, unreviewed notes into the curated store.

### Gaps
- No end-to-end test of shared SKILL.md behavior across both agents was done. Codex's handling of Claude-only frontmatter keys is assumed to be "ignored", not verified.
- No official statement was found that Codex follows `@path` imports or arbitrary file pointers in AGENTS.md deterministically.
