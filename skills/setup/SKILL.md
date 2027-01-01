---
name: setup
description: Install or repair the Kneepad package behind this plugin. Use when Kneepad is missing, the plugin asks on every tool call with an install message, or the user asks to set Kneepad up.
---

# Kneepad setup

The plugin is only the wiring. The rule engine is the `kneepad` pip
package (Python 3.11+, no runtime dependencies, local only).

1. Check first: `kneepad --version`. If it prints a version, Kneepad is
   installed; run `/kneepad:doctor` instead of reinstalling.
2. If it is missing, ask the user before installing anything, then run
   `python3 -m pip install kneepad` (on Windows: `py -m pip install
   kneepad`). In a virtualenv-managed project, prefer `pipx install
   kneepad` or `uv tool install kneepad` if the user already uses those,
   so the hook finds it on PATH in every project.
3. Do **not** run `kneepad init --claude-code`. This plugin already
   registers the PreToolUse hook; running init as well checks every tool
   call twice. Init is only for people not using the plugin.
4. Verify, do not assume: `kneepad doctor`, then
   `kneepad check 'rm -rf /'` (must deny, exit 20) and
   `kneepad check 'git status'` (must allow, exit 0). Report the actual
   output. A restart of Claude Code may be needed for PATH changes.
5. Optional, only if the user asks: `kneepad coverage` shows what the
   hook has and has not seen; configuration lives in
   `~/.kneepad/config.toml`.

If pip fails (externally managed environment, no network, old Python),
report the exact error and the alternative that fits, instead of retrying
blindly with `--break-system-packages`.
