# Kneepad for Claude Code

A local safety layer for Claude Code. Before a shell command, file write
or MCP tool call runs, Kneepad checks it against 265 rules and answers
allow, ask or deny. Selected risky-but-recoverable operations get a local
safety snapshot first, and decisions go into a tamper-evident audit log.
Everything runs on your machine. No cloud service, no telemetry.

This plugin is the wiring. The rule engine is the
[kneepad](https://github.com/workupsandy/kneepad) pip package
(Python 3.11+, no runtime dependencies), so install that too. If the
package is missing, the plugin does not silently do nothing: it warns at
session start and asks you to confirm every checked tool call until
Kneepad is installed.

## Paste this into your agent

Copy this into Claude Code (or any coding agent with shell access) and it
will set Kneepad up and prove it works:

```text
Install Kneepad for Claude Code and verify it, step by step:

1. Run: python3 -m pip install kneepad   (Windows: py -m pip install kneepad)
   If pip refuses because the environment is externally managed, use
   pipx install kneepad or uv tool install kneepad instead. Do not use
   --break-system-packages.
2. Run: claude plugin marketplace add workupsandy/kneepad-claude-plugin
3. Run: claude plugin install kneepad@kneepad
4. Do NOT run "kneepad init --claude-code". The plugin already registers
   the hook; running init too would check every tool call twice. If
   ~/.claude/settings.json already has a PreToolUse hook running
   "kneepad hook claude", tell me and ask before removing it.
5. Verify and show me the actual output of each:
   - kneepad --version
   - kneepad doctor
   - kneepad check 'rm -rf /'    (must deny, exit code 20)
   - kneepad check 'git status'  (must allow, exit code 0)
6. Tell me to restart Claude Code, then confirm the guard is live with
   /kneepad:doctor. Do not claim it is protecting the session until the
   checks above have passed.
```

## Install it yourself

```bash
pip install kneepad
claude plugin marketplace add workupsandy/kneepad-claude-plugin
claude plugin install kneepad@kneepad
```

Or inside a Claude Code session:

```text
/plugin marketplace add workupsandy/kneepad-claude-plugin
/plugin install kneepad@kneepad
/reload-plugins
```

Try it without installing, from a clone of this repository:

```bash
claude --plugin-dir ./claude-plugin
```

## What it checks

The plugin registers one `PreToolUse` hook for
`Bash|PowerShell|Write|Edit|MultiEdit|NotebookEdit|mcp__.*` (the same
matcher `kneepad init --claude-code` installs) and forwards each payload
unchanged to `kneepad hook claude`.

- **Allow** is silence, not an approval. Kneepad never prints allow, so
  Claude Code's normal permission prompts still apply to safe commands.
- **Ask** means risky but recoverable or context-dependent, for example
  `terraform destroy`. You decide.
- **Deny** means catastrophic or non-overridable, for example `rm -rf /`.
- If Kneepad is missing, crashes or times out, the hook answers **ask**
  with the reason. It never fails open into a silent allow.

Kneepad is not a sandbox, container, permission system or backup. It
catches accidents and common agent mistakes. Read the
[threat model](https://github.com/workupsandy/kneepad) before relying on
it in a production workflow.

## Commands

| Command | What it does |
|---|---|
| `/kneepad:doctor` | Check the install and confirm the hook is really firing |
| `/kneepad:coverage` | Show tool calls the hook never saw (blind spots, uncovered tools) |
| `/kneepad:check <command>` | What Kneepad would decide, without running the command |
| `/kneepad:setup` | Install or repair the kneepad package behind the plugin |

## One hook, not two

Use either this plugin **or** `kneepad init --claude-code`, not both.
Both register the same hook, so together every tool call is checked
twice, with duplicate audit entries, snapshots and prompts. Moving from
init to the plugin: run `kneepad uninstall` to remove the settings-file
hook, then install the plugin. Moving back: disable or uninstall the
plugin, then run `kneepad init --claude-code`.

Note: `kneepad doctor` looks for the settings-file hook, so on a
plugin-only install it may report the Claude Code hook as not installed.
Use `/kneepad:doctor` and `/kneepad:coverage` to confirm the plugin hook
is firing.

## Uninstall

```bash
claude plugin uninstall kneepad@kneepad
pip uninstall kneepad   # optional; removes the rule engine too
```

## Development

This repository is both the plugin and its own marketplace:
`.claude-plugin/plugin.json` is the manifest and
`.claude-plugin/marketplace.json` lists the plugin with source `./`, so
`claude plugin marketplace add <owner>/<repo>` works against the repo
root.

```bash
claude plugin validate --strict .
python3 tests/test_hook.py
```

The hook tests drive `hooks/kneepad_hook.py` with sample PreToolUse
payloads. They use an installed kneepad if present, otherwise a source
checkout pointed to by `KNEEPAD_SRC`, and also cover the
kneepad-not-installed path.

## License

MIT. Kneepad itself: https://github.com/workupsandy/kneepad
