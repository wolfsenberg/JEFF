---
name: jeff-log
description: Save chosen memories (decisions, reusable prompts, preferences, lessons, facts, tasks) from this session into JEFF's git journal. Run only when the user types /jeff-log.
disable-model-invocation: true
allowed-tools: Bash(jeff *)
---

# /jeff-log: save what matters to JEFF

Optional focus from the user: $ARGUMENTS

1. **Pick memories from the visible conversation only.** Keep:
   - `decision`: what was chosen and *why*
   - `prompt`: a prompt the user wants to reuse (copy it word for word)
   - `preference`: how the user likes things done
   - `lesson`: something learned, especially from a mistake
   - `fact`: a stable, confirmed fact about a project or setup
   - `task`: open work or a known blocker

   Skip chit-chat, raw logs, large code dumps, anyone else's personal data, and **all secrets** (keys, tokens, passwords).
   Never turn a guess into a fact. If earlier parts of the conversation were compacted or are not visible, set `"partial": true`.
   If the user gave a focus above, keep only that.

2. **Write the payload** as JSON to a temporary file (for example in the scratchpad), not inside any repo:

   ```json
   {
     "source": "claude-code",
     "partial": false,
     "notes": [
       {
         "type": "decision",
         "title": "Short, specific title (max 120 chars)",
         "body": "1-6 plain sentences. Include the why.",
         "tags": ["lowercase-tag"],
         "scope": "project"
       }
     ]
   }
   ```

   `scope` is `project` (the current repo, detected by JEFF) or `global` (applies everywhere; preferences default to global).
   Use `"source": "codex"` when running in Codex.

3. **Preview.** From the current working directory run:
   `jeff log --file <payload-path>`
   Show the user the preview as printed.

4. **Ask for approval** (all, some, or none). Edit the payload to match the answer.
   Only after the user clearly approves in this conversation, run:
   `jeff log --file <payload-path> --apply`

5. **Report the receipt** exactly as JEFF printed it. JEFF commits locally and never pushes; do not claim anything was pushed.

If the `jeff` command is not found or fails, say so and stop. Never write notes into the journal by hand.
