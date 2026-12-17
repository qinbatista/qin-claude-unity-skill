# Claude Code compatibility

| Item | Value |
| --- | --- |
| Pack version | see `plugin/.claude-plugin/plugin.json` |
| Last verified Claude Code | 2.1.345 (desktop-bundled CLI, macOS arm64), 2026-12-14 |
| Minimum Claude Code | 2.1.x with skills-dir plugins (`claude plugin init`, `<name>@skills-dir`) |
| Shared memory | No vault code here; `qin-claude-skills` follows qin-llm-wiki and owns vault access |
| Python | 3.9+ (tested with `/usr/bin/python3` 3.9.6). Image tools need Pillow 10.1+ (and numpy where noted); video evidence needs ffmpeg |
| Unity | Rules target Unity 2022.3 LTS and Unity 6; native fixtures were recorded with Unity 6000.6.7f1 / 6000.7.0f1. No Unity Editor is required to install or test the pack itself |
| Unity's official plugin | `unity` 0.1.10-beta, 35 guides, checked 2026-12-17; optional. `tests/test_official_unity.py` reports added or removed guides |
| Platforms | macOS verified; Linux expected (POSIX paths, `fcntl` locks); Windows untested (`py -3`, no `fcntl`) |

## Claude Code features this pack depends on

Each row is something a Claude Code release could change. Re-check every row during an
[upgrade](UPGRADE.md).

| Feature | Used for | Verified how |
| --- | --- | --- |
| skills-dir plugin: a folder with `.claude-plugin/plugin.json` under `~/.claude/skills/` loads in place as `<name>@skills-dir` | Global, cross-project install without editing `settings.json` | `claude plugin list --json`, `claude plugin details qin-claude-unity-skill@skills-dir` |
| Plugin Skill namespace `/<plugin>:<skill>` | Manual invocation, no collision with other packs | Fresh-session invocation |
| `SKILL.md` frontmatter `name`, `description`, `when_to_use` | Natural-language routing; combined text must stay under 1,536 characters | `tests/test_structure.py` |
| Skill body loaded only on invocation; listing budget about 1% of context | Low always-on cost | `claude plugin details` projected cost |
| `${CLAUDE_SKILL_DIR}` substitution in Skill bodies | Script paths independent of install location | Fresh-session invocation runs a script |
| Plugin `hooks/hooks.json`, `SessionStart` matchers `startup|resume|clear|compact`, `hookSpecificOutput.additionalContext` | In Unity projects only: one routing line and outstanding tagged Unity runs | `tests/test_hooks.py`, `tools/verify.py --installed` |
| `${CLAUDE_PLUGIN_ROOT}` in hook commands | Hook script path | Installed hook smoke test |
| Plugin subagents in `agents/*.md` (`name`, `description`, `tools`, `model`) | `unity-runtime-reviewer` independent runtime-cost review | `claude plugin details` inventory |
| `CLAUDE_CONFIG_DIR` | Isolated installs for tests; Claude home resolution | `tests/test_installer.py` |
| `CLAUDE_CODE_SESSION_ID` (environment of Bash tool calls) | Task identity for Cache runs and memory provenance | Script fallbacks when absent |
| `claude plugin validate` | Manifest, frontmatter and hook schema | `tools/verify.py` |

Not used on purpose: `settings.json` edits, global `~/.claude/CLAUDE.md` edits, permission
rules, `disable-model-invocation`, `context: fork`, a bundled MCP server, output styles. Unity MCP
is documented as an optional, user-installed channel (`unity-code-skill/references/unity-mcp.md`). Each would add
always-on cost or change user-owned configuration without a demonstrated need.

## Known limits

- The plugin name contains "claude"; `claude plugin validate` warns that it "reads as
  Anthropic's own". The name is the owner's chosen pack name and is kept. It matters only
  for public marketplace submission.
- `claude -p` live checks need an authenticated CLI. In the desktop app the bundled CLI is
  not on `PATH` and is not logged in by itself, so model-in-the-loop checks run inside an
  app session instead.
- The SessionStart hook only adds reminders. Every rule it mentions also lives in a Skill,
  so nothing breaks where hook output is absent (for example inside a subagent).

## Version policy

Semantic versioning on `plugin/.claude-plugin/plugin.json`:

- **Major**: a Skill is renamed or removed, a script's command-line interface changes
  incompatibly, or a shared on-disk format changes.
- **Minor**: new Skill, reference, script, hook signal or agent; a new Claude Code feature
  adopted.
- **Patch**: wording, fixes, tests.

The top entry of `CHANGELOG.md` must equal the manifest version (`tests/test_structure.py`).
