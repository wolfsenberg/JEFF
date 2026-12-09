---
name: jeff-forget
description: Permanently remove one memory from JEFF's journal after showing a preview. Run only when the user types /jeff-forget.
disable-model-invocation: true
allowed-tools: Bash(jeff *)
---

# /jeff-forget

Memory: $ARGUMENTS
(If the line above shows a literal `$ARGUMENTS` placeholder or is empty, use the user's message that invoked this skill.)

1. If no exact id was given, find it with `jeff recall "<keywords>"` and confirm which memory the user means.
2. Run `jeff forget <id>` and show the preview, including that git history still contains it.
3. Only after the user explicitly confirms in this conversation, run `jeff forget <id> --yes`.
4. Report the result as printed.
