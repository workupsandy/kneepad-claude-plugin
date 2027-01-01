---
name: doctor
description: Check that Kneepad is installed and actually guarding this Claude Code setup. Use when the user asks whether Kneepad is working, after installing the plugin, or after a Kneepad ask/deny they did not expect.
allowed-tools: Bash(kneepad doctor), Bash(kneepad --version), Bash(pip show kneepad)
---

# Kneepad doctor

Run these and report the result plainly, in this order:

1. `kneepad --version` - if this fails, Kneepad is not installed or not on
   PATH. Tell the user to run `pip install kneepad` (Python 3.11+) and
   restart Claude Code. Until then the plugin asks on every checked tool
   call instead of checking it.
2. `kneepad doctor` - report every line that is not a pass, verbatim, then
   the fix it suggests.

Two things to check yourself, because doctor was written for the
`kneepad init` install route:

- **Double hook.** If `~/.claude/settings.json` or the project
  `.claude/settings.json` also contains a PreToolUse hook running
  `kneepad hook claude`, Kneepad runs twice per tool call (duplicate audit
  entries and snapshots, double prompts). Tell the user to keep one route:
  with this plugin installed, remove the settings hook with
  `kneepad uninstall`, or disable this plugin. Do not edit their settings
  without asking.
- **Doctor's hook line.** Doctor looks for the settings-file hook, so with
  a plugin-only install it may report the Claude Code hook as not
  installed. That alone is not a failure: this plugin registers the same
  hook. Confirm the plugin hook is live instead by running
  `/kneepad:check rm -rf /` (must say deny) and noting that real tool
  calls since the session started appear in `kneepad coverage`.

Never claim Kneepad is guarding the session based only on the plugin being
enabled. Claim it only when the version command works and a check or
coverage run shows the hook firing.
