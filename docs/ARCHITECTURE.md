# Architecture and porting conventions

This repository is the Claude Code edition of Qin's Unity Skill pack. It started from
`qin-unity-skills@938daac` (see the first commit) and is now maintained independently.
Nothing here reads, links to, or synchronizes with the Codex edition.

## Layout

```
plugin/                          Install payload (a Claude Code plugin)
  .claude-plugin/plugin.json     Name, version (single source of truth), description
  skills/unity-*-skill/          Ten Skills with references/, scripts/, assets/ (templates, C# sources, media)
  skills/unity-code-skill/tests/ C# checker unit tests (not installed)
  hooks/hooks.json               SessionStart hook: silent outside Unity projects
  hooks/session_start.py
  agents/unity-runtime-reviewer.md
.claude-plugin/marketplace.json  Optional marketplace entry for future Git distribution
.claude/skills/testing-skill/    Project Skill: test map, catalog/routing tests, native replay preparers
skills/ai-index/                 Maintainer index for this repository (never installed)
examples/                        Native Unity sample projects and recorded evidence (never installed)
docs/                            UI guide builder, YoFaAssets comparison, maintainer docs
tools/                           Installer, updater, uninstaller, verifier (not installed)
tests/                           Pack-level regression tests (not installed)
```

The installer copies `plugin/` (minus `tests/`, caches and VCS files) to
`~/.claude/skills/qin-claude-unity-skill/`, which Claude Code loads in every project as
`qin-claude-unity-skill@skills-dir`. Skills are invoked as `/qin-claude-unity-skill:<skill>`.
Receipts and rollback backups live in `~/.claude/qin-skill-packs/`.

## Routing

- Descriptions carry English and Chinese trigger phrases; `unity-code-skill` is the entry for
  mixed or unfamiliar Unity work and links the [task menu](../plugin/skills/unity-code-skill/references/global-skill-routing.md#choose-by-task).
- `read_topic.py` returns one section with its prerequisites, so a Skill loads only the rules
  the current operation needs.
- Every Unity change ends with `unity-performance-skill`'s runtime cost review; the hook
  reminds of this only inside Unity projects.
- General work (task scope, Git, Cache, memory, verification) belongs to the separately
  installed general pack `qin-claude-skills`. Unity Skills name it in plain text; they never
  link across packs, because repository and install layouts differ.
- Live Editor access goes through Unity's CLI or official MCP server when the user has installed
  them ([unity-mcp.md](../plugin/skills/unity-code-skill/references/unity-mcp.md)).
- Engine topics without a procedure here go to the official `unity` plugin's `unity:using-unity`
  ([official-unity-skill.md](../plugin/skills/unity-code-skill/references/official-unity-skill.md)).
  This pack does not bundle an MCP server and does not use the `unity` plugin name.

## Porting conventions

The general pack's conventions apply (Claude home resolution, `QIN_` environment names,
`CLAUDE_CODE_SESSION_ID`, Python 3.9+, no Codex runtime coupling enforced by
`tests/test_isolation.py`). Unity-specific compatibility points:

1. **Asset identity is preserved.** Deterministic GUID seeds in `compose_water.py` keep their
   original `qin-unity-skills/...` strings so generated assets keep the same GUIDs on every client.
2. **Shared project formats** (`unity-task.json` receipts, `Cache/temp-*` runs, `UnityTest_<hex>`
   asset tags, `project-memory-owners.json`) are unchanged, so Codex and Claude can work in the
   same Unity project.
3. **The general pack's Workflow scripts** are found at
   `${CLAUDE_CONFIG_DIR:-~/.claude}/skills/qin-claude-skills/skills/workflow-skill/scripts`
   when installed; every Unity script still works without them and says so.
4. **Optional dependencies** (Pillow, numpy, ffmpeg, Unity Editor, devices) are detected at
   run time; tests skip with a reason instead of failing.
