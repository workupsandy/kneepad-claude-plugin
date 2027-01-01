#!/usr/bin/env python3
"""Drive the plugin hook wrapper with sample Claude Code payloads.

Uses an installed kneepad if one is on PATH. Otherwise set KNEEPAD_SRC to
a kneepad source checkout's src/ directory and a shim is built for it.
Run: python3 tests/test_hook.py
"""

from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
HOOK = os.path.join(ROOT, "hooks", "kneepad_hook.py")
FAILURES = []


def check(label: str, condition: bool, detail: str = "") -> None:
    print(f"{'PASS' if condition else 'FAIL'}  {label}" + (f"  {detail}" if detail and not condition else ""))
    if not condition:
        FAILURES.append(label)


def payload(tool: str, tool_input: dict) -> bytes:
    return json.dumps(
        {
            "session_id": "test-session",
            "transcript_path": "/tmp/test-transcript.jsonl",
            "cwd": ROOT,
            "hook_event_name": "PreToolUse",
            "tool_name": tool,
            "tool_input": tool_input,
            "tool_use_id": "toolu_test",
        }
    ).encode()


def run_hook(mode: str, data: bytes, env: dict) -> tuple[int, str]:
    proc = subprocess.run(
        [sys.executable, HOOK, mode], input=data, capture_output=True, env=env, timeout=60
    )
    return proc.returncode, proc.stdout.decode("utf-8", "replace").strip()


def decision(out: str) -> str | None:
    if not out:
        return None  # silence = no opinion = normal permission flow
    return json.loads(out)["hookSpecificOutput"]["permissionDecision"]


def main() -> int:
    # 1. JSON validity and manifest/marketplace agreement.
    manifests = {}
    for rel in (".claude-plugin/plugin.json", ".claude-plugin/marketplace.json", "hooks/hooks.json"):
        with open(os.path.join(ROOT, rel), encoding="utf-8") as fh:
            manifests[rel] = json.load(fh)
        check(f"valid JSON: {rel}", True)
    plugin = manifests[".claude-plugin/plugin.json"]
    market = manifests[".claude-plugin/marketplace.json"]
    check("marketplace entry name matches plugin name",
          market["plugins"][0]["name"] == plugin["name"] == "kneepad")
    check("marketplace source is repo root", market["plugins"][0]["source"] == "./")
    matcher = manifests["hooks/hooks.json"]["hooks"]["PreToolUse"][0]["matcher"]
    check("matcher covers shell, writes and MCP",
          matcher == "Bash|PowerShell|Write|Edit|MultiEdit|NotebookEdit|mcp__.*", matcher)

    with tempfile.TemporaryDirectory() as tmp:
        env = dict(os.environ, KNEEPAD_HOME=os.path.join(tmp, "kneepad-home"))
        env.pop("KNEEPAD_BIN", None)
        src = os.environ.get("KNEEPAD_SRC")
        if src:
            shim = os.path.join(tmp, "kneepad")
            with open(shim, "w", encoding="utf-8") as fh:
                fh.write(f'#!/bin/sh\nexec "{sys.executable}" -m kneepad "$@"\n')
            os.chmod(shim, 0o755)
            env["KNEEPAD_BIN"] = shim
            env["PYTHONPATH"] = src + os.pathsep + env.get("PYTHONPATH", "")
            print(f"engine: source checkout at {src}")
        elif shutil.which("kneepad"):
            print(f"engine: installed {shutil.which('kneepad')}")
        else:
            print("engine: none found; set KNEEPAD_SRC or pip install kneepad")
            return 2

        # 2. Real decisions through the wrapper.
        code, out = run_hook("pre-tool-use", payload("Bash", {"command": "rm -rf /"}), env)
        check("rm -rf / -> deny", code == 0 and decision(out) == "deny", out)
        code, out = run_hook("pre-tool-use", payload("Bash", {"command": "git status"}), env)
        check("git status -> silence (no opinion, normal permissions)", code == 0 and out == "", out)
        code, out = run_hook("pre-tool-use", payload("Bash", {"command": "terraform destroy"}), env)
        check("terraform destroy -> ask", code == 0 and decision(out) == "ask", out)
        code, out = run_hook(
            "pre-tool-use",
            payload("Write", {"file_path": os.path.expanduser("~/.ssh/authorized_keys"), "content": "x"}),
            env,
        )
        check("write to ~/.ssh/authorized_keys -> ask or deny",
              code == 0 and decision(out) in ("ask", "deny"), out)
        code, out = run_hook("pre-tool-use", b"not json", env)
        check("malformed payload -> ask (fail closed)", code == 0 and decision(out) == "ask", out)
        code, out = run_hook("session-start", b"{}", env)
        check("session start with kneepad present -> silence", code == 0 and out == "", out)

        # 3. Kneepad missing: graceful, fail-closed, with install hint.
        missing = dict(env, KNEEPAD_BIN=os.path.join(tmp, "no-such-kneepad"))
        code, out = run_hook("pre-tool-use", payload("Bash", {"command": "git status"}), missing)
        check("kneepad missing -> ask with pip install hint",
              code == 0 and decision(out) == "ask" and "pip install kneepad" in out, out)
        code, out = run_hook("session-start", b"{}", missing)
        check("session start with kneepad missing -> warning",
              code == 0 and "pip install kneepad" in out, out)

    print(f"\n{len(FAILURES)} failure(s)" if FAILURES else "\nall checks passed")
    return 1 if FAILURES else 0


if __name__ == "__main__":
    raise SystemExit(main())
