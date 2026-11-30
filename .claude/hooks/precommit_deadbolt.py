#!/usr/bin/env python3
"""PreToolUse hook on `git commit`: scan the staged files with DeadBolt first.

DeadBolt (github.com/TAM-DS/deadbolt) finds leaked credentials and risky MCP
configs. Exit codes from `deadbolt audit --staged`: 0 clean, 1 findings, 2 error.
A finding blocks the commit and sends the report back to Claude.
"""

from __future__ import annotations

import json
import re
import shutil
import subprocess
import sys


def main() -> None:
    try:
        event = json.load(sys.stdin)
    except json.JSONDecodeError:
        sys.exit(0)
    command = str((event.get("tool_input") or {}).get("command", ""))
    if not re.search(r"\bgit\s+commit\b", command):
        sys.exit(0)
    if shutil.which("deadbolt") is None:
        print(
            "DeadBolt is not installed, so staged files were not scanned. Install it with "
            "`pip install git+https://github.com/TAM-DS/deadbolt`.",
            file=sys.stderr,
        )
        sys.exit(2)
    proc = subprocess.run(["deadbolt", "audit", "--staged"], capture_output=True, text=True)
    if proc.returncode == 0:
        sys.exit(0)
    verdict = "found problems" if proc.returncode == 1 else "could not finish the scan"
    print(
        f"DeadBolt {verdict} in the staged files. Commit blocked.\n{proc.stdout}{proc.stderr}",
        file=sys.stderr,
    )
    sys.exit(2)


if __name__ == "__main__":
    main()
