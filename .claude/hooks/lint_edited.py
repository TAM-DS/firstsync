#!/usr/bin/env python3
"""PostToolUse hook: run ruff on a Python file right after Claude edits it.

Exit 2 hands ruff's output back to Claude so it fixes the problem in the same
turn, instead of the problem surfacing later in CI.
"""

from __future__ import annotations

import json
import shutil
import subprocess
import sys


def main() -> None:
    try:
        event = json.load(sys.stdin)
    except json.JSONDecodeError:
        sys.exit(0)
    path = str((event.get("tool_input") or {}).get("file_path", ""))
    if not path.endswith(".py") or shutil.which("ruff") is None:
        sys.exit(0)
    proc = subprocess.run(["ruff", "check", path], capture_output=True, text=True)
    if proc.returncode != 0:
        print(f"ruff found problems in {path}:\n{proc.stdout}{proc.stderr}", file=sys.stderr)
        sys.exit(2)
    sys.exit(0)


if __name__ == "__main__":
    main()
