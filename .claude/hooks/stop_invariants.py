#!/usr/bin/env python3
"""Stop hook: before Claude finishes, confirm FirstSync's core invariant still holds.

Runs tests/test_invariants.py (under a second). If it fails, exit 2 keeps Claude
working and hands it the failure. `stop_hook_active` prevents an endless loop when
Claude has already been sent back once.
"""

from __future__ import annotations

import json
import os
import subprocess
import sys


def main() -> None:
    try:
        event = json.load(sys.stdin)
    except json.JSONDecodeError:
        event = {}
    if event.get("stop_hook_active"):
        sys.exit(0)
    root = os.environ.get("CLAUDE_PROJECT_DIR", ".")
    proc = subprocess.run(
        [sys.executable, "-m", "pytest", "-q", "tests/test_invariants.py"],
        cwd=root,
        capture_output=True,
        text=True,
    )
    if proc.returncode != 0:
        print(
            "FirstSync's invariant test failed. The model must not gain a tool that "
            f"writes, approves, migrates or syncs.\n{proc.stdout[-3000:]}",
            file=sys.stderr,
        )
        sys.exit(2)
    sys.exit(0)


if __name__ == "__main__":
    main()
