---
name: coverage
description: Show what the Kneepad hook never saw - blind spots and uncovered tools - by reconciling its ledger with Claude Code session transcripts. Use when the user asks what Kneepad missed, whether the hook is really firing, or wants a coverage/CI gate.
allowed-tools: Bash(kneepad coverage *), Bash(kneepad coverage)
---

# Kneepad coverage

Run `kneepad coverage` (add the user's flags if they gave any, for example
`--days 30`, `--agent claude`, `--format json`).

Report, in plain language:

- How many tool calls the hook saw versus how many the transcripts show.
- **Blind spots**: calls the hook should have seen and did not. These mean
  the hook was not loaded, crashed, or was bypassed for those calls. Name
  the sessions/dates involved.
- **Uncovered tools**: tools outside the plugin matcher
  (`Bash|PowerShell|Write|Edit|MultiEdit|NotebookEdit|mcp__.*`). A tool
  listed here is not checked at all.
- What Kneepad would have said about each unseen call, if the report
  includes it. Flag any unseen call that would have been ask or deny
  first; that is the finding that matters.

Caveats to pass on, briefly: a call cancelled before it ran can look like
a blind spot, and the ledger records only tool name, session and call id,
never commands or paths. For CI, `kneepad coverage --fail-on-gap` exits 1
on a blind spot or uncovered tool.

If `kneepad` is not found, say so and give the install command:
`pip install kneepad`. Do not invent coverage numbers.
