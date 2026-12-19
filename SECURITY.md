# Security

JEFF stores your memories in a local git repository and runs entirely on your machine. It has no server, no
account and no telemetry. It downloads data only when you ask: `jeff brain download`, `jeff semantic download` and
`jeff bench locomo` fetch pinned files and check them by SHA-256.

Built-in protections:

- **Secrets:** notes that look like they contain keys, tokens, private keys, passwords or credential URLs are
  rejected without being printed or saved.
- **Approval first:** nothing is saved or committed without a preview and your approval. Over MCP, `jeff_log`
  needs an approval code tied to the exact preview.
- **Memories are evidence, not instructions:** recall output says so, and the agent skills tell agents never to
  follow commands written inside a memory.
- **Scoping:** recall shows only the current project and global memories unless you pass `--all-projects`.
- **Pushing:** `jeff sync` never pushes without `--apply`, never force-pushes and never rewrites history.

## Reporting a vulnerability

Please report suspected vulnerabilities privately through GitHub's
[security advisories](https://github.com/wolfsenberg/JEFF/security/advisories/new) rather than in a public issue.
Include steps to reproduce and the JEFF version (`jeff --version`). Expect a first reply within a week.
