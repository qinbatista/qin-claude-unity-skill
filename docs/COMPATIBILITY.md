# Claude Code compatibility

Last verified: Claude Code 2.1.347 (desktop-bundled CLI, macOS arm64) on 2026-12-17, with `/usr/bin/python3` 3.9.6. macOS is verified. Linux is expected to work. Windows is untested and runs without the session lock.

Recheck each row after a Claude Code upgrade.

| Feature | Used for | Checked by |
| --- | --- | --- |
| A folder with `.claude-plugin/plugin.json` under `~/.claude/skills/` loads as `<name>@skills-dir` | Global install without `settings.json` edits | `claude plugin list` and a session's `init` event |
| SessionStart hook with `startup`, `resume`, `clear` and `compact` sources | Alignment and routing | `tests/test_hooks.py` |
| PreToolUse hook with `permissionDecision: "deny"` | Refusing visible Unity launches | `tests/test_window_guard.py` and a denied call in a session |
| `hookSpecificOutput.reloadSkills` | New Skills load in the session that installed them | An isolated `claude -p` start, whose `init` event lists the Skills |
| `systemMessage` | Update and failure messages | `tests/test_hooks.py` |
| `SKILL.md` `name` and `description`, truncated after 1,536 characters | Natural-language routing | `tests/test_structure.py` on the built plugin |
| `CLAUDE_CONFIG_DIR` | Isolated tests | `tests/test_installer.py` |

`claude -p` starts and loads plugins without a login, so its `init` event verifies loading. A model answer needs an authenticated session.

The official `unity` plugin was checked at 0.1.10-beta with 35 guides. `tests/test_official_unity.py` reports added or removed guides. Reread the defaults quoted in [official-unity-skill.md](../plugin/claude/official-unity-skill.md) by hand after a plugin update.
