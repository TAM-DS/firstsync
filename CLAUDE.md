# FirstSync: instructions for Claude Code

FirstSync onboards a new customer's Salesforce data into a B2B product. Claude inspects the
org and proposes field mappings. Deterministic code runs the dry-run, migration and sync. A
person approves before anything is written. Read `docs/SPEC.md` before changing behaviour.

You are working on the code that governs another Claude agent. The rules below apply to
you as well.

## The invariant: never break this

**The model proposes. Deterministic code decides what is authorized. A person decides what happens.**

- The MCP server (`src/firstsync/mcp_server.py`) exposes only read-only or proposal-producing
  tools. The current 11 are listed in `TOOL_NAMES`. Never add a tool that writes to
  Salesforce or the target, approves, migrates, syncs, deletes or exposes a credential.
  `tests/test_invariants.py` enforces this, and a Stop hook runs that test.
- Approval, migration and sync are human CLI commands (`firstsync approve | migrate | sync`).
  Do not run them. If a task seems to need one, stop and ask Tracy to run it.
- Proposals are data. A transformation rule uses only the 11 operations in `rules.py`, with
  at most 8 steps. Never add a path that executes model output as code.
- Tools take a connection handle such as `org_b`, never a credential. Sampled values are
  masked in `masking.py` before the model sees them. Do not weaken masking to make a test pass.
- The dry-run, migration and sync all build rows with the same `build_row`. Keep it that
  way, so that what the administrator previews is exactly what loads.

If a change would weaken any of these, stop and explain the trade-off. Do not make it.

## Evaluation rules

- **Org E is held out.** Do not open `orgs/org_e/`, the `ORG_E` key in
  `src/firstsync/orgs/answer_keys.py` or `build_org_e` in `generate.py` while you work on
  prompts, tool descriptions or answer keys. A hook blocks reads of `orgs/org_e/`.
- `results/*.json` is written only by `scripts/run_eval.py`. Never edit it by hand. A hook
  blocks it.
- An answer-key change needs a reason, logged in `docs/` (see `docs/week2-first-eval.md`).
  A hook asks Tracy before any answer-key edit.
- Every result is tied to the `MAP_SYSTEM` prompt hash (`prompt_hash()`). If you change the
  prompt, say so. Earlier results no longer describe the current prompt.
- Live model runs cost money, so a hook asks first. `--baseline` and `--rescore` are free.
- Report numbers as they came out. Misses are explained, not hidden: see "Small model
  against large" in the README for the house style.

## Commands

```bash
pip install -e ".[dev]"                     # add ,agent for Claude runs, ,portal for the UI
pytest -q                                   # offline: no network, no API key
ruff check . && mypy src                    # CI runs both, plus pytest
python scripts/run_eval.py --baseline       # free: name matching, no model
python scripts/run_eval.py --rescore FILE   # free: score saved proposals again
python scripts/run_eval.py --orgs org_b --runs 3   # paid: needs ANTHROPIC_API_KEY
firstsync portal                            # http://localhost:8000
```

## Conventions

- Python 3.11+, ruff (line length 100, rules E F I B UP), mypy with `check_untyped_defs`.
- Tests stay offline. The Salesforce client is tested against mocked HTTP. Never call a
  live org from a test.
- Tool descriptions are part of the interface. When you change one, say why. A vague
  description contributed to one of Haiku's misses.
- Each README claim links to evidence. If you change behaviour, update the README table
  "What is and is not tested" in the same change.
- Never read or print `.env`. Never commit secrets. A hook runs DeadBolt on staged files
  before every `git commit`.

## Where things are

| Path | What it holds |
| --- | --- |
| `src/firstsync/mcp_server.py` | The 11 MCP tools and the audit wrapper |
| `src/firstsync/agent.py` | Prompts (`DESCRIBE_SYSTEM`, `MAP_SYSTEM`) and the Agent SDK options |
| `src/firstsync/rules.py`, `mapping.py` | Rule format and proposal validation |
| `src/firstsync/dryrun.py`, `migrate.py`, `sync.py` | Deterministic engines |
| `src/firstsync/approval.py` | Hash-bound approval |
| `src/firstsync/eval/` | Scoring, the baseline and defect scoring |
| `orgs/` | Six synthetic orgs with answer keys (E is held out) |
| `.claude/` | This project's Claude Code permissions, hooks and skills |
