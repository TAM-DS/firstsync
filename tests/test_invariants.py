"""FirstSync's core invariant: the model can read and propose, never authorize or write.

These tests fail if anyone, human or agent, gives the MCP server a tool that could
approve, migrate, sync, delete or write. Changing the allowlist below is a design
decision that needs a human reviewer and an update to docs/SPEC.md.
"""

from __future__ import annotations

import ast
from pathlib import Path

from firstsync.mcp_server import TOOL_NAMES

SERVER = Path(__file__).resolve().parents[1] / "src" / "firstsync" / "mcp_server.py"

# The reviewed set of tools the model may call. Every one reads or stores a proposal.
ALLOWED = {
    "sf_check_access",
    "sf_describe_object",
    "sf_count_records",
    "sf_sample_records",
    "target_get_schema",
    "rule_test",
    "mapping_propose",
    "dryrun_start",
    "dryrun_get_results",
    "migration_get_status",
    "sync_get_status",
}

FORBIDDEN_VERBS = (
    "approve", "migrate", "sync_run", "sync_start", "delete", "write",
    "insert", "update", "upsert", "exec", "shell", "token", "credential", "secret",
)


def _decorated_tools() -> list[str]:
    tree = ast.parse(SERVER.read_text())
    names = []
    for node in ast.walk(tree):
        if isinstance(node, ast.FunctionDef | ast.AsyncFunctionDef):
            for dec in node.decorator_list:
                target = dec.func if isinstance(dec, ast.Call) else dec
                if isinstance(target, ast.Attribute) and target.attr == "tool":
                    names.append(node.name)
    return names


def test_tool_names_match_the_reviewed_allowlist():
    assert set(TOOL_NAMES) == ALLOWED


def test_every_registered_tool_is_in_tool_names():
    # Catches a tool registered on the server but left out of TOOL_NAMES.
    assert sorted(_decorated_tools()) == sorted(TOOL_NAMES)


def test_no_tool_name_suggests_authority_or_a_write():
    for name in TOOL_NAMES:
        if name.endswith("_get_status"):
            continue  # read-only views over results a person produced
        for verb in FORBIDDEN_VERBS:
            assert verb not in name, f"{name} looks like it could {verb}"
