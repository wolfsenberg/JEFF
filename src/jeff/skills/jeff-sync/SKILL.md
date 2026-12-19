---
name: jeff-sync
description: Preview, then sync the JEFF journal with its private remote (bring in other machines' memories, push yours). Run only when the user types /jeff-sync.
disable-model-invocation: true
allowed-tools: Bash(jeff *)
---

# /jeff-sync

1. Run `jeff sync` and show the preview (remote, commits waiting).
2. If there is no remote, show JEFF's instructions. Never add a remote unless the user gives the exact URL; then run `jeff sync --set-remote <url>` and remind them the repository must be private.
3. Only after the user explicitly approves syncing in this conversation, run `jeff sync --apply`. It first brings in memories saved on other machines, then pushes.
4. Report exactly what JEFF printed. JEFF never force-pushes or rewrites history; if it reports SYNC_BLOCKED (for example, both machines changed the same memory), explain and stop. Do not resolve journal conflicts yourself.
