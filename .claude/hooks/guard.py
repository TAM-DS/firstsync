#!/usr/bin/env python3
"""PreToolUse guard for Claude Code working on FirstSync.

Claude Code sends the pending tool call as JSON on stdin. This script prints a
permission decision (deny or ask) with a reason, or prints nothing to leave the
normal permission flow in charge. It never approves anything by itself.

The rules mirror FirstSync's own design: the agent that builds the system works
under the same separation it enforces.
"""

from __future__ import annotations

import json
import re
import sys

PATH_TOOLS = {"Read", "Edit", "Write", "MultiEdit", "NotebookEdit", "Grep", "Glob"}
WRITE_TOOLS = {"Edit", "Write", "MultiEdit", "NotebookEdit"}

HELD_OUT = re.compile(r"(^|[/\s'\"=])orgs/org_e(/|\b)|\borg_e/")
RESULTS = re.compile(r"(^|/)results/[^/]+\.json$")
ANSWER_KEY = re.compile(r"(answer_key\.json|orgs/answer_keys\.py)$")
HUMAN_ONLY = re.compile(r"\bfirstsync\s+(approve|migrate|sync)\b")
PAID_EVAL = re.compile(r"\brun_eval\.py\b")
FREE_EVAL = re.compile(r"--(baseline|rescore)\b")
OUTWARD = re.compile(r"\b(git\s+push|fly\s+deploy|gh\s+pr\s+merge)\b")


def decide(decision: str, reason: str) -> None:
    print(
        json.dumps(
            {
                "hookSpecificOutput": {
                    "hookEventName": "PreToolUse",
                    "permissionDecision": decision,
                    "permissionDecisionReason": reason,
                }
            }
        )
    )
    sys.exit(0)


def paths_in(tool_input: dict) -> list[str]:
    keys = ("file_path", "path", "notebook_path", "pattern")
    return [str(tool_input[k]) for k in keys if tool_input.get(k)]


def check_paths(tool: str, tool_input: dict) -> None:
    for path in paths_in(tool_input):
        if HELD_OUT.search(path) or path.rstrip("/").endswith("org_e"):
            decide(
                "deny",
                "orgs/org_e is the held-out org. It must not be read while prompts, tool "
                "descriptions or answer keys are being tuned. See CLAUDE.md.",
            )
        if tool in WRITE_TOOLS and RESULTS.search(path):
            decide(
                "deny",
                "results/*.json is written only by scripts/run_eval.py. Re-run the "
                "evaluation instead of editing results by hand.",
            )
        if tool in WRITE_TOOLS and ANSWER_KEY.search(path):
            decide(
                "ask",
                "This edits an answer key. Every key change needs a reason logged in docs/. "
                "Approve only if that reason is stated.",
            )


def check_bash(command: str) -> None:
    if PAID_EVAL.search(command) and "--held-out" in command:
        decide(
            "ask",
            "This runs the held-out evaluation on org E. It has already been run once and "
            "published. Approve only if Tracy wants a new final run.",
        )
    if HELD_OUT.search(command) or re.search(r"\borg_e\b", command):
        decide("deny", "This command touches org_e, the held-out org. See CLAUDE.md.")
    if HUMAN_ONLY.search(command):
        decide(
            "deny",
            "Approve, migrate and sync are human-only steps in FirstSync. Ask Tracy to run "
            "this command herself.",
        )
    if PAID_EVAL.search(command) and not FREE_EVAL.search(command):
        decide("ask", "This evaluation calls Claude through the API and costs money.")
    if OUTWARD.search(command):
        decide("ask", "This publishes outside this machine (push, deploy or merge).")


def main() -> None:
    try:
        event = json.load(sys.stdin)
    except json.JSONDecodeError:
        sys.exit(0)  # not our input; leave the normal permission flow in charge
    tool = event.get("tool_name", "")
    tool_input = event.get("tool_input") or {}
    if tool in PATH_TOOLS:
        check_paths(tool, tool_input)
    elif tool == "Bash":
        check_bash(str(tool_input.get("command", "")))
    sys.exit(0)


if __name__ == "__main__":
    main()
