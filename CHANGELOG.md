# Changelog

Changes to the Claude shell. The installed version always equals [qin-unity-skills](https://github.com/qinbatista/qin-unity-skills), which records changes to the Skills. Entries before 2026-12-17 (automatic alignment) used this repository's own version numbers.

## 2026-12-23, no windows

- A PreToolUse hook refuses calls that would open the Unity Editor, Hub, Simulator, an emulator or a built player, and C# test code that opens a Game window in batch mode.
- `background-only.md` lists the windowless command for each need. `HeadlessCapture.cs` records Play Mode screenshots and MP4 in batch mode, checked with Unity 6000.3.6f1 and 6000.7.0f1 on Built-in and URP.
- The session line states the rule in every folder.

## 2026-12-17, automatic alignment

First aligned version: Qin Unity 3.32.0, up from 10 to 15 Skills.

- Every session start compares the plugin with the installed Qin Unity pack by version and content, and installs a difference at once. The first start of a day also checks GitHub for Qin Unity, Qin Optimization and Qin Artstation.
- The routing line applies in every folder, so the pack no longer needs to be named.
- Removed the hand-ported Skill copy, its tests, examples and guides. `qin-unity-skills` owns them. The last ported state is commit a055cdf.
- Removed the marketplace entry and `tools/update.py`. `tools/install.py` installs and aligns.
- Moved the Unity MCP and official Unity guides to `plugin/claude/` and added `host.md`.

## 1.1.0 - 2026-12-17

Connects the pack to Unity's official `unity` plugin (`unity:using-unity`, checked at 0.1.10-beta). `tools/verify.py --installed` passes with
Claude Code 2.1.347.

### Added
- `unity-code-skill/references/official-unity-skill.md`: which side leads each of the 35 official guides, how to open one, and which rule wins on conflict.
- Task menu and Code menu rows for engine topics this pack has no procedure for.
- `tests/test_official_unity.py`: every official guide has exactly one route, compared with the installed plugin when present.

### Changed
- `unity-code-skill` routing text and the SessionStart line start here before `unity:using-unity`.
- `unity-mcp.md` prefers `unity command` for an open Editor with the Pipeline package and lists both plugin install methods.

## 1.0.0 - 2026-12-14

First Claude Code edition, ported from `qin-unity-skills@938daac`. Verified with Claude Code 2.1.345.

### Added
- Shared memory note: no vault code in this pack; project memory goes through `qin-claude-skills`, which follows qin-llm-wiki, and both update together.
- Claude Code plugin layout (`plugin/`) installed as the skills-dir plugin `qin-claude-unity-skill@skills-dir`.
- `tools/` installer, updater, status, rollback, uninstaller and `verify.py`; receipts and backups in `~/.claude/qin-skill-packs/`.
- SessionStart hook that is silent outside Unity projects and reports outstanding tagged Unity runs inside them.
- `unity-runtime-reviewer` subagent for an independent runtime-cost review.
- `unity-code-skill/references/unity-mcp.md`: when to use Unity's official MCP server, the official `unity` plugin, Unity CLI or these Skills.
- Pack-level tests: structure, links, Codex isolation, hooks, installer.
- Maintainer docs: architecture, authoring, compatibility, upgrade, Codex parity; README.zh.md.

### Changed
- All ten Skills: Claude frontmatter with English and Chinese triggers; script paths via `${CLAUDE_SKILL_DIR}`.
- `read_topic.py` accepts `qin-claude-unity-skill:<skill>`; `unity_task_workspace.py` finds the general pack's Workflow in the Claude home; `review_project.py` takes its task id from `CLAUDE_CODE_SESSION_ID`.
- Repository test map moved to `.claude/skills/testing-skill`; catalog tests read `plugin.json` and frontmatter instead of Codex metadata.
- Delivery: local commits; push only on explicit request.

### Removed
- Codex-only metadata and distribution: `agents/openai.yaml`, plugin mirror, `skills.json`, publish and Pages workflows.
