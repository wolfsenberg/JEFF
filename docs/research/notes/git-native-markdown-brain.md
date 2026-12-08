# Git-native, markdown-based "second brain" / dev journal (knowledge base = git repo)

Research date: 2026-12-08. User context: Windows 11, VS Code + Claude Code, private GitHub repo. About 20 tool calls. Primary sources were preferred, and secondary sources are flagged where used.

## Q1. Tooling options: Obsidian + Obsidian Git, Logseq, Foam, Dendron, plain TIL repos, ADRs

### Takeaway
On Windows the most mature option is an Obsidian vault with the Obsidian Git plugin (it uses system git, auto commit-and-sync every X minutes, and Git Credential Manager for auth), or a plain markdown folder edited in VS Code (optionally with Foam). Dendron is effectively dead. Logseq's new DB version is no longer file-first, though in 2026 it added a markdown mirror (one-way so far). Simon Willison's TIL is the reference pattern for a git repo plus GitHub Actions that turns markdown into a searchable SQLite/Datasette site.

### Cited Findings
**Obsidian Git (Vinzent03/obsidian-git)**
- It automatically commits, pulls and pushes "on a schedule" and auto-pulls on startup. Vinzent03 has maintained it since March 2021, taking over from the original developer denolehov, and the repo moved to his account in July 2024. At fetch time it had about 89 open issues and 17 open PRs. — [GitHub: Vinzent03/obsidian-git](https://github.com/Vinzent03/obsidian-git)
- Mobile support is "experimental" and "highly unstable": no SSH auth, repo size limited by memory, no rebase merge strategy, no submodules, and clone/pull can crash. The author points mobile users to GitSync instead. Desktop (Windows) uses native git. — [GitHub: Vinzent03/obsidian-git](https://github.com/Vinzent03/obsidian-git)
- The docs recommend configuring commit-and-sync to "run automatically every X minutes". The pull or push step can be switched off, which leaves commit-only, commit-and-pull or commit-and-push. — [Obsidian Git docs: Start here](https://publish.obsidian.md/git-doc/Start+here)
- Windows auth over HTTPS needs Git 2.29 or newer with Git Credential Manager (`git config credential.helper` should print `manager`). A sign-in window appears on the first push/pull/clone. SSH also works if the key is loaded in ssh-agent. — [Obsidian Git docs: Authentication](https://publish.obsidian.md/git-doc/Authentication)

**Foam (VS Code)**
- Foam is a "personal knowledge management system built on Visual Studio Code and GitHub". It offers wikilinks, block anchors, embeds, backlinks, a graph view, daily notes, templates, tags and note properties. Notes are standard markdown, and git-based version control is listed as a built-in benefit, with a guide on syncing via source control. The docs now live at docs.foam.md (redirected from foambubble.github.io). — [Foam docs](https://docs.foam.md/)

**Dendron**
- A Feb 2023 blog post says Dendron is "officially in maintenance mode". A PR to add a "halted development" notice to the README was opened on Feb 13, 2024 (#3979). I did not access the original announcement. — [Random Geekery](https://randomgeekery.org/post/2023/02/dendron-is-officially-in-maintenance-mode/); [dendronhq/dendron PRs](https://www.github.com/dendronhq/dendron/pulls)

**Logseq**
- The DB version (Logseq 2.0 beta, GitHub tag 2.0.1) stores the graph in a database. Built-in git backup is off for DB graphs (secondary sources). — [Kompozy](https://kompozy.io/news/logseq-2-0-db-version-beta); [Logseq DB changelog](https://discuss.logseq.com/t/logseq-db-changelog/30013?page=2)
- A May 2026 update added a "Markdown Mirror" that "writes a plain markdown projection of your blocks to a folder on disk" so it can be grepped or versioned with git. It is currently one-way ("read-only mirror"). Two-way sync "is in active development on a feature branch and not yet shipped". — [Logseq forum, What's New May 16 2026](https://discuss.logseq.com/t/whats-new-with-logseq-db-may-16th-2026/35020)
- The release date is unclear: a secondary source gives July 13, 2026 for the 2.0.1 public beta, but forum posts reference the tag earlier. — [Logseq forum](https://discuss.logseq.com/t/logseq-db-changelog/30013/34); [gitclear 2.0.1](https://www.gitclear.com/open_repos/logseq/logseq/release/2.0.1)

**Plain-markdown TIL repos**
- jbranchaud/til: "1931 TILs and counting", about 2,434 commits, about 80 topic folders (git, javascript, vim, postgres...), one markdown file per TIL named with a kebab-case slug, and a README that indexes every TIL by category. It has about 14.2k stars and uses a private notes submodule (`til-notes-private`). — [GitHub: jbranchaud/til](https://github.com/jbranchaud/til)
- simonw/til: a GitHub Actions workflow runs on push. It checks out with `fetch-depth: 0` because "my script derives created/updated dates for each TIL by inspecting the git history". `build_database.py` uses GitPython and sqlite-utils to load `*/*.md` into SQLite. `update_readme.py` rewrites the README between `<!-- index starts -->` and `<!-- index ends -->` markers and commits only if `git diff` shows a change. The DB is published with `datasette publish` (originally to Vercel/Now) at til.simonwillison.net, with plugins datasette-render-markdown and datasette-template-sql. — [Simon Willison, "Using a self-rewriting README powered by GitHub Actions to track TILs" (2020)](https://simonwillison.net/2020/Apr/20/self-rewriting-readme/)
- Search on the TIL site is a custom SQL query in metadata.json that joins `til` to the `til_fts` FTS index using `escape_fts(:q)`, ordered by rank, limit 20. — [same post](https://simonwillison.net/2020/Apr/20/self-rewriting-readme/)
- build_database.py enables FTS on title and body with the porter tokenizer and triggers. The site shows "related TILs" via an SQLite FTS query. — [build_database.py via ripgrep.datasette.io](https://ripgrep.datasette.io/-/ripgrep/view/til/build_database.py); [TIL: related content](https://til.simonwillison.net/sqlite/related-content)

**ADRs / MADR**
- MADR 4.0.0 (released 2024-09-17) is the latest version, with full, "bare" and "minimal" templates. Sections: Title; Context and Problem Statement (required); Decision Drivers (optional); Considered Options (required); Decision Outcome (required, with optional Consequences/Confirmation); Pros and Cons of the Options; More Information. — [MADR site](https://adr.github.io/madr/)
- MADR YAML frontmatter (all optional): `status` (proposed | rejected | accepted | deprecated | "superseded by ADR-0123"), `date` (YYYY-MM-DD, last updated), `decision-makers`, `consulted`, `informed`. Files are named `NNNN-title-with-dashes.md` and usually live in `docs/decisions/`, with optional category subfolders. — [MADR site](https://adr.github.io/madr/)

### Inferences
- For a Windows + VS Code + Claude Code user, a plain markdown folder (optionally opened in Obsidian as well) avoids lock-in. Obsidian, Foam and Claude Code all read the same files. Logseq DB is a poor fit until two-way markdown sync ships.
- Obsidian Git's timed auto-commit is a problem if the goal is "each commit = one meaningful note". Interval commits produce many small "vault backup: <date>" style commits. Better: turn off auto-commit and commit manually with a descriptive message per note, or use auto-commit only as a safety net on a separate branch. Only default-branch commits count toward the contribution graph (see Q5).
- The ADR and TIL formats are natural "atomic note" types: one decision or one learning per file, with a slug filename.

### Gaps
- I could not confirm Obsidian Git's exact default intervals, the commit-message template placeholders, or its latest version and release date. The pages I fetched did not state them.
- I found no primary-source statement of Foam's current release cadence or maintenance status in 2026.
- adr-tools (npryce) was not fetched. Its status and Windows usability are unverified (it is a bash script, so on Windows it presumably needs Git Bash or WSL; this is an inference).

## Q2. Making the repo searchable by AI agents (grep, SQLite FTS, embeddings, MCP, Basic Memory): trade-offs at hundreds to a few thousand notes

### Takeaway
At hundreds to a few thousand notes, letting the agent itself grep/glob/read (Claude Code's default "agentic search") is simple, always fresh and usually enough, especially when notes have consistent frontmatter and descriptive filenames. Add SQLite FTS (BM25 ranking) or hybrid FTS + local embeddings (for example Basic Memory via MCP) when vocabulary mismatch or ranking starts to matter.

### Cited Findings
- Claude Code's creator Boris Cherny has said early versions used a local vector DB, but the team found agentic search (glob/grep/read in a loop) worked better: simpler, and without the staleness, security and privacy issues of a re-indexed embedding store. He also described the evaluation as mostly informal ("mostly vibes"). These are secondary write-ups of a Latent Space podcast (May 2025) and posts; I did not verify them against the original. — [Pragmatic Engineer: Building Claude Code with Boris Cherny](https://newsletter.pragmaticengineer.com/p/building-claude-code-with-boris-cherny?open=false); [officechai summary](https://officechai.com/ai/claude-researcher-explains-how-agentic-search-performed-better-than-rag-for-code-generation/); [smartscope.blog](https://smartscope.blog/en/ai-development/practices/rag-debate-agentic-search-code-exploration/)
- Commentators note that agentic grep has weaknesses (no semantic or synonym matching), and one cited benchmark found RAG ahead at large corpus scale. These are secondary and opinion sources. — [Medium: Code Retrieval: Grep, RAG, or Both?](https://medium.com/@jhanavibehl/code-retrieval-grep-rag-or-both-706cdefd0b70); [dev.to: The representation problem](https://dev.to/chen115y/the-representation-problem-why-rag-vs-agentic-search-is-the-wrong-debate-4j8f)
- Basic Memory stores knowledge as plain markdown in a local folder (default `~/basic-memory`) that Obsidian can open directly, so wikilinks, frontmatter and the graph view work. It indexes the folder in SQLite (or Postgres) with hybrid full-text + vector search (FastEmbed local embeddings), plus an optional cross-encoder reranker. — [GitHub: basicmachines-co/basic-memory](https://github.com/basicmachines-co/basic-memory)
- Basic Memory MCP tools include `bm_write`, `bm_read`, `bm_edit`, `bm_move`, `bm_delete`, `bm_search`, `bm_list`, `bm_find` and `bm_context` (knowledge graph). `BASIC_MEMORY_READ_ONLY=true` hides the write tools. To add it to Claude Code, run `claude mcp add basic-memory -- uvx basic-memory mcp`. A Claude Code plugin (`bm install claude-code`) adds session-start briefings and pre-compaction checkpoints. The changelog references v0.18 to v0.20. — [GitHub: basic-memory](https://github.com/basicmachines-co/basic-memory)
- Simon Willison's pattern is a SQLite FTS5 index built from markdown in CI, with search ranked by FTS rank. — [simonwillison.net 2020](https://simonwillison.net/2020/Apr/20/self-rewriting-readme/)
- Logseq's markdown mirror exists so that users can "grep or ripgrep" their graph (secondary summary of the forum post). — [Logseq forum May 2026](https://discuss.logseq.com/t/whats-new-with-logseq-db-may-16th-2026/35020)

### Inferences
- Below about 2-3k short notes, ripgrep over the whole vault is effectively instant, so recall failures come from vocabulary mismatch, not speed. Mitigations without embeddings: consistent `type`/`tags` frontmatter, descriptive titles and filenames, a generated index file (README digest or `INDEX.md`) the agent reads first, and a pointer in CLAUDE.md telling the agent where the brain lives and how to grep it.
- An SQLite FTS index (BM25, porter stemming) adds ranking and stemming. It can be built locally by a script or in CI, but it must be rebuilt after edits.
- Embeddings and hybrid search (Basic Memory) help with fuzzy "have I solved something like this before?" queries. The costs are a Python/uv dependency, an index that can go stale, and MCP tool overhead. Read-only mode is advisable if the user wants every write to be a deliberate, reviewed git commit.
- An MCP filesystem server adds little for Claude Code, which already has native file tools. It matters more for clients without file access.

### Gaps
- I found no rigorous, primary-source benchmark of grep vs FTS vs embeddings on personal note corpora of 100 to 3,000 notes. The size trade-offs above are inference.
- I did not verify Basic Memory's exact current version number or its Windows-specific install caveats.

## Q3. Frontmatter schemas and atomic notes

### Takeaway
Use a small, consistent YAML frontmatter: `type` (decision | preference | lesson | til | prompt), `tags`, `project`/`scope`, `date`, `status`, and `supersedes`/`superseded_by`. Borrow MADR's status vocabulary for decisions, keep one idea per file, and use slug filenames, as in jbranchaud/til and MADR.

### Cited Findings
- MADR frontmatter: `status` (proposed/rejected/accepted/deprecated/"superseded by ADR-0123"), `date`, `decision-makers`, `consulted`, `informed`. Files are numbered `NNNN-title-with-dashes.md`. — [MADR](https://adr.github.io/madr/)
- Basic Memory notes use frontmatter `title`, `type`, `permalink` and `tags`. Body "observations" are written as `- [category] text #tag` and "relations" as typed wikilinks (for example `requires [[X]]`). Bare links are indexed as `links_to`. — [basic-memory README](https://github.com/basicmachines-co/basic-memory)
- In TIL repos each note is its own small file in a topic folder with a kebab-case slug name, and the README index is generated or curated. — [jbranchaud/til](https://github.com/jbranchaud/til); [simonw self-rewriting README](https://simonwillison.net/2020/Apr/20/self-rewriting-readme/)
- Simon Willison derives created/updated dates from git history instead of frontmatter. — [simonwillison.net](https://simonwillison.net/2020/Apr/20/self-rewriting-readme/)

### Inferences
- Suggested schema (synthesis, not from a single source):
  ```yaml
  ---
  title: Use uv instead of pip for new Python projects
  type: decision        # decision | preference | lesson | til | prompt
  tags: [python, tooling]
  scope: global         # or project name
  date: 2026-12-08
  status: accepted      # proposed | accepted | deprecated | superseded
  supersedes: 0007-use-pip-tools
  ---
  ```
- If notes are written in Basic Memory's observation syntax they become graph-queryable, but that ties the content to one tool's conventions. Plain frontmatter is portable.
- Atomicity rule: one decision, lesson or prompt per file, and one note per commit. The commit message should mirror the title (for example `decision: use uv for python projects`). This also makes `git log` a readable journal.
- A CI frontmatter linter can enforce the schema (see Q5).

### Gaps
- I found no widely adopted standard schema specifically for "AI-agent memory" notes beyond tool-specific ones (Basic Memory) and MADR.

## Q4. Privacy: private repo, keeping secrets out, separating sensitive notes

### Takeaway
A private repo is necessary but not sufficient. GitHub's free user-level push protection covers only public repos, and repo-level push protection requires GitHub Secret Protection (a paid product). The user should therefore run a local pre-commit secret scanner (gitleaks, now in security-patch-only mode, or its successor Betterleaks) and keep sensitive material in a separate repo or submodule, or out of git entirely.

### Cited Findings
- "Push protection for users ... Is enabled by default" and "Stops you from pushing secrets to public repositories on GitHub". It does not cover private repos. Repository-level push protection "Requires GitHub Secret Protection to be enabled". — [GitHub Docs: About push protection](https://docs.github.com/en/code-security/secret-scanning/introduction/about-push-protection)
- Gitleaks pre-commit config:
  ```yaml
  repos:
    - repo: https://github.com/gitleaks/gitleaks
      rev: v8.24.2
      hooks:
        - id: gitleaks
  ```
  Then run `pre-commit autoupdate` and `pre-commit install`. `SKIP=gitleaks` bypasses the hook once. `gitleaks git` scans history; `detect` and `protect` have been deprecated since v8.19.0. The README says Gitleaks is "feature complete" and will receive only security patches, with focus moving to Betterleaks. — [GitHub: gitleaks/gitleaks](https://github.com/gitleaks/gitleaks)
- jbranchaud/til keeps private notes in a separate submodule (`til-notes-private`). — [jbranchaud/til](https://github.com/jbranchaud/til)
- Contribution counts from private repos are hidden by default. "By default, your contribution graph and Achievements only show activity from public repositories". Private contributions can be shown in anonymized form via a profile setting. — [GitHub Docs: Contributions on your profile](https://docs.github.com/en/account-and-profile/concepts/contributions-on-your-profile)

### Inferences
- pre-commit hooks run only on local `git commit`. Obsidian Git also invokes system git, so hooks should fire there too (inferred, not verified). Running gitleaks in a CI Action on the private repo is a second line of defence, but it catches secrets after they have already been pushed.
- Separation pattern: a `private/` directory listed in `.gitignore`, or a second private repo/submodule for sensitive notes. Never paste credentials, client data or tokens into "prompt" notes. Note that Basic Memory and similar tools index everything in the folder they are pointed at.

### Gaps
- I did not verify whether GitHub Secret Protection can be purchased or enabled for personal-account private repos in Dec 2026, nor Betterleaks' maturity or pre-commit support.
- I did not verify whether Obsidian Git respects pre-commit hooks on Windows (for example, whether Python/pre-commit is on the PATH Obsidian sees).

## Q5. GitHub Actions that add value, and whether Actions commits count toward the contribution graph

### Takeaway
Useful Actions include building an SQLite/FTS index or static site, regenerating a README digest, and linting frontmatter. Commits made by `github-actions[bot]` do not count as the user's contributions, because GitHub counts only commits whose author email is linked to the user's account, on the default branch (or gh-pages), in a non-fork repo. The genuine activity therefore comes from the user's own note commits. For a private repo it only appears on the graph if "private contributions" is enabled, and then anonymized.

### Cited Findings
- Commits count only if all of these hold: "The email address used to make the commits is associated with your account on GitHub", "The commits were made in a standalone repository, not a fork", and they were made in "the repository's default branch" or the `gh-pages` branch. In addition, at least one of: the user is a collaborator/org member, has forked the repo, or opened a PR/issue in it. — [GitHub Docs: Profile contributions reference](https://docs.github.com/en/account-and-profile/reference/profile-contributions-reference)
- The activity timeline includes "commits you've made or co-authored". Contributions are timestamped in UTC. Private-repo activity is hidden unless the user enables private contributions, which then shows anonymized counts. — [GitHub Docs: Contributions on your profile](https://docs.github.com/en/account-and-profile/concepts/contributions-on-your-profile)
- GitHub's troubleshooting docs say it can take up to 24 hours for contributions to appear. Squash-merged PR commits don't count individually. Commits removed from the default branch (for example by force-push) no longer count. — [GitHub Docs: Troubleshooting missing contributions](https://docs.github.com/en/account-and-profile/how-tos/contribution-settings/troubleshooting-missing-contributions); [Community discussion #186739](https://github.com/orgs/community/discussions/186739)
- Simon Willison's workflow is an example of the value-add pattern: on push it builds SQLite with FTS, regenerates the README index, commits only when the README changed, and deploys Datasette. — [simonwillison.net](https://simonwillison.net/2020/Apr/20/self-rewriting-readme/)

### Inferences
- `github-actions[bot]` has no email linked to the user's account, so its commits do not count. This follows from the email rule; GitHub docs don't name the bot explicitly. A workflow that commits as the user's identity would technically count, but it would be automated, not genuine, activity, which defeats the user's goal.
- Recommended Actions for a private brain repo:
  - (1) A frontmatter/schema lint that fails the run on a missing `type` or `date`. Read-only, no commits.
  - (2) A gitleaks scan.
  - (3) Building an `index.json` or SQLite FTS file as a workflow artifact, or committing a README digest as the bot.
  - (4) Optionally rendering a static site. A private repo's GitHub Pages visibility depends on plan, which is unverified.

  Bot commits that regenerate the README add noise to `git log` and force a `git pull` before the next local commit. Many users prefer to generate the digest locally in a pre-commit hook, or to publish only a workflow artifact.
- Work on the default branch (main) directly, with the commit email set to a verified GitHub email. Feature branches or squash-merges would remove or merge individual note commits from the count.

### Gaps
- I did not locate an explicit GitHub doc line about `github-actions[bot]` and contributions. The conclusion follows from the email-association rule.
- I did not verify GitHub Pages availability for private repos on a free personal plan as of Dec 2026.
