---
name: jeff-rate
description: Rate one of JEFF's memories as good, bad or wrong so the fly brain learns what matters. Run only when the user types /jeff-rate.
disable-model-invocation: true
allowed-tools: Bash(jeff *)
---

# /jeff-rate: teach the fly

Arguments: $ARGUMENTS (a memory id or a description of it, then good, bad or wrong, optionally a reason)
(If the line above shows a literal `$ARGUMENTS` placeholder or is empty, use the user's message that invoked this skill.)

1. If the user gave a description instead of an id, find it with `jeff recall "<keywords>"` and confirm which memory they mean.
2. Run `jeff rate <id> <good|bad|wrong> [--reason "<short reason>"]`.
   - `good`: this memory was useful.
   - `bad`: not useful or not relevant.
   - `wrong`: it is incorrect; JEFF also marks it disputed so recall stops returning it.
3. Show JEFF's output as printed, including which similar memories moved.

Never rate on the user's behalf without their instruction. Do not put secrets in the reason.
