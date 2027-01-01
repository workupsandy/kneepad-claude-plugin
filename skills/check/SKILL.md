---
name: check
description: Ask Kneepad what it would decide about a command, without running it. Use when the user asks whether a command is safe, why Kneepad blocked something, or wants to test the guard.
argument-hint: <command>
allowed-tools: Bash(kneepad check *)
---

# Kneepad check

Run `kneepad check` with the user's command as a single quoted argument,
for example `kneepad check 'rm -rf /'`. Never run the command itself.

Report the decision and the rule/reason Kneepad gives:

- Exit 0, allow: Kneepad has no objection. Claude Code's normal permission
  flow still applies; allow is not a safety guarantee.
- Exit 10, ask: risky but recoverable or context-dependent. Explain what
  makes it risky and the safer form of the command if there is one.
- Exit 20, deny: catastrophic or non-overridable. Do not suggest ways to
  phrase the same action so it slips past the rule. If the user has a
  legitimate need, suggest the narrow, scoped version of the operation
  (exact path, exact resource, dry run first) and check that instead.

If `kneepad` is not found, say so and give the install command:
`pip install kneepad`.
