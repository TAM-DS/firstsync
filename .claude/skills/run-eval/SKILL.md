---
name: run-eval
description: Run and report a FirstSync mapping evaluation the house way. Use when asked to evaluate a prompt, tool-description or model change, compare models, or refresh the README results.
---

# Run a FirstSync evaluation

The goal is a number someone else can reproduce and trust. Follow these steps in order.

1. **Say what changed.** Name the change being measured: the prompt, a tool description, the
   model or an answer key. Print the current prompt hash with
   `python -c "from firstsync.agent import MAP_SYSTEM, prompt_hash; print(prompt_hash(MAP_SYSTEM))"`.
2. **Run the free floor first.** `python scripts/run_eval.py --baseline`. A model result means
   something only next to this floor.
3. **Ask before spending.** Estimate the cost from the README (about $0.16 per org per run on
   Sonnet, about $0.014 on Haiku) and get Tracy's go-ahead. Then run three runs per org:
   `python scripts/run_eval.py --runs 3`, with `FIRSTSYNC_MODEL` set if comparing models.
4. **Never touch org E.** It is held out, and the held-out result is already published. Do not
   run `--held-out` unless Tracy asks for a new final run, and do not read its files.
5. **Read the misses, not just the score.** For every field that isn't `correct`, open the
   proposal in `results/` and classify it: a real misreading, a protocol slip (the right idea
   in the wrong form), or a problem with a tool description or answer key. Count extra
   questions as well as accuracy.
6. **Report it plainly.** Update the README tables with the date, model, prompt hash, runs per
   org and cost. Link the raw file in `results/`. Say what the change did and did not show,
   and log any answer-key change with its reason in `docs/`.

Never edit `results/*.json` by hand, and never round a miss away.
