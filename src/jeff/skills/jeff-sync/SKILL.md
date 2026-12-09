---
name: jeff-sync
description: Preview, then push JEFF journal commits to its private remote. Run only when the user types /jeff-sync.
disable-model-invocation: true
allowed-tools: Bash(jeff *)
---

# /jeff-sync

1. Run `jeff sync` and show the preview (remote, commits waiting).
2. If there is no remote, show JEFF's instructions. Never add a remote unless the user gives the exact URL; then run `jeff sync --set-remote <url>` and remind them the repository must be private.
3. Only after the user explicitly approves the push in this conversation, run `jeff sync --apply`.
4. Report exactly what JEFF printed. JEFF never force-pushes; if it reports SYNC_BLOCKED, explain and stop.
