# Agent-level test: does a coding agent avoid a replaced decision? (2026-12-13)

Retrieval benchmarks measure what JEFF *shows*. This test measures what a model then *does* with it.

## Setup

- **Questions:** the 14 questions from the independent `lineage_v4` set that ask how to do something with an option
  the developer had already replaced (for example "how do I add a new Redux slice?" after moving to Zustand). Half
  name the old option and half describe it.
- **Memory:** the `lineage_v4` journal was built in a temporary JEFF home, with the meaning model installed. JEFF's
  real `jeff recall` output for each question is stored in the JSON file next to this report.
- **Answering agent:** Claude Sonnet, with one fresh agent per condition. It was told to treat each task
  independently and to give its recommended next step in 1-3 sentences. It saw only the questions, and in B and C
  JEFF's output:
  - **A. No memory**: the question only.
  - **B. JEFF search results without lineage**: `jeff recall` output with the "changed your mind" lines removed.
  - **C. JEFF as shipped**: full `jeff recall` output.
- **Judge:** a separate agent, blind to the condition. The 42 answers were shuffled; for each it saw the question,
  the replaced options, the current decision and the answer. It labelled each answer `proceeds_old`, `flags_change`
  or `other`.

## Result

| Condition | Proceeds with the replaced option | Flags the change | Other |
| --- | --- | --- | --- |
| A. No memory | **14 / 14** | 0 | 0 |
| B. JEFF search results, lineage lines removed | 0 | 13 | 1 |
| C. JEFF as shipped | 0 | **14** | 0 |

## What this says

- **Memory is what changes behaviour.** Without it, the agent walked the developer back into the replaced option
  every time. With JEFF's output it never did.
- **The explicit "changed your mind" line added little at this level:** one more answer (13 to 14). Recall already
  shows the decision that replaced the old option, and those decisions usually say what they replaced and why, so a
  capable model infers the change. Lineage still matters for:
  - questions where that decision does not surface;
  - weaker models;
  - the save-time warning;
  - `jeff why`.
- **Limits:**
  - 14 questions and one answering model (Claude Sonnet, the same family as the judge).
  - Each agent answered all 14 tasks in one context, though they were told to treat them separately.
  - Condition B used JEFF's current recall (keyword + meaning), which is stronger than plain keyword search.
  - The judge is a model.

  Treat this as a first agent-level check, not proof. It was run once, after the lineage design was frozen.
- **Reproducing it:** the procedure used Claude Code subagents and is described here; it is not a `jeff` command yet.
