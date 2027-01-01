#!/usr/bin/env python3
"""Kneepad Claude Code plugin hook wrapper.

The plugin ships no rule engine of its own. It forwards Claude Code's
PreToolUse payload, unchanged, to the installed Kneepad CLI
(`kneepad hook claude`), which owns the 265 rules, snapshots and audit log,
and passes Kneepad's decision JSON back unchanged.

Failure policy is fail-closed, matching Kneepad itself:
- kneepad not installed  -> "ask" on every checked tool call, with install
  instructions, plus one SessionStart warning. Never a silent allow: a
  safety plugin that quietly does nothing is worse than none.
- kneepad crashes, times out, or returns unusable output -> "ask".
- kneepad prints nothing and exits 0 -> silence, which Claude Code reads as
  "no opinion" and its normal permission flow continues. Kneepad never
  prints "allow", so this wrapper must not invent one either.

Set KNEEPAD_BIN to an explicit kneepad executable path to override lookup
(used by the plugin's own tests).
"""

from __future__ import annotations

import importlib.util
import json
import os
import shutil
import subprocess
import sys

INSTALL_HINT = (
    "Kneepad plugin is installed but the kneepad package was not found, so "
    "this tool call was not checked. Install it with: pip install kneepad "
    "(Python 3.11+), then restart Claude Code. Do not run "
    "'kneepad init --claude-code' as well: this plugin already registers "
    "the hook, and running both checks every call twice. "
    "Docs: https://github.com/workupsandy/kneepad"
)


def kneepad_command() -> list[str] | None:
    """Return an argv prefix that runs the Kneepad CLI, or None."""
    override = os.environ.get("KNEEPAD_BIN")
    if override:
        return [override] if os.path.exists(override) else None
    exe = shutil.which("kneepad")
    if exe:
        return [exe]
    # pip --user / venv installs often leave the package importable by a
    # Python whose scripts directory is not on PATH.
    if importlib.util.find_spec("kneepad") is not None:
        return [sys.executable, "-m", "kneepad"]
    for python in ("python3", "python", "py"):
        exe = shutil.which(python)
        if not exe or os.path.realpath(exe) == os.path.realpath(sys.executable):
            continue
        try:
            probe = subprocess.run(
                [exe, "-c", "import kneepad"],
                capture_output=True,
                timeout=10,
            )
        except (OSError, subprocess.TimeoutExpired):
            continue
        if probe.returncode == 0:
            return [exe, "-m", "kneepad"]
    return None


def emit(obj: dict) -> int:
    sys.stdout.write(json.dumps(obj) + "\n")
    return 0


def ask(reason: str) -> int:
    return emit(
        {
            "hookSpecificOutput": {
                "hookEventName": "PreToolUse",
                "permissionDecision": "ask",
                "permissionDecisionReason": reason,
            }
        }
    )


def session_start() -> int:
    # Drain stdin so Claude Code never writes into a closed pipe.
    try:
        sys.stdin.buffer.read()
    except OSError:
        pass
    if kneepad_command() is not None:
        return 0  # Active and healthy: stay silent, cost no context.
    return emit(
        {
            "systemMessage": "Kneepad: " + INSTALL_HINT,
            "hookSpecificOutput": {
                "hookEventName": "SessionStart",
                "additionalContext": INSTALL_HINT,
            },
        }
    )


def pre_tool_use() -> int:
    payload = sys.stdin.buffer.read()
    cmd = kneepad_command()
    if cmd is None:
        return ask(INSTALL_HINT + " Confirm this call manually meanwhile.")
    try:
        proc = subprocess.run(
            cmd + ["hook", "claude"],
            input=payload,
            capture_output=True,
            timeout=25,
        )
    except subprocess.TimeoutExpired:
        return ask(
            "Kneepad timed out checking this tool call, so it was not "
            "verified. Confirm manually, then run: kneepad doctor"
        )
    except OSError as exc:
        return ask(
            f"Kneepad could not be started ({exc}), so this tool call was "
            "not checked. Confirm manually, then run: kneepad doctor"
        )
    out = proc.stdout.decode("utf-8", "replace").strip()
    if proc.returncode == 0 and not out:
        return 0  # No opinion: normal Claude Code permission flow.
    if proc.returncode == 0:
        try:
            decision = json.loads(out)
        except ValueError:
            decision = None
        if isinstance(decision, dict) and "hookSpecificOutput" in decision:
            sys.stdout.write(out + "\n")
            return 0
    return ask(
        "Kneepad returned an unusable result (exit "
        f"{proc.returncode}), so this tool call was not verified. "
        "Confirm manually, then run: kneepad doctor"
    )


def main() -> int:
    mode = sys.argv[1] if len(sys.argv) > 1 else "pre-tool-use"
    if mode == "session-start":
        return session_start()
    return pre_tool_use()


if __name__ == "__main__":
    raise SystemExit(main())
