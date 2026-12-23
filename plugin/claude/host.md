# Qin Unity in Claude Code

The Skills in this plugin are the same files that Codex uses, at the same version. Read their text with the substitutions below. The Skill text is identical.

**Never open a window.** Every Editor, player, simulator and capture run stays in the background, and a hook refuses visible launches. Before the first run read [Work without opening a window](background-only.md).

| Shared text | In Claude Code |
| --- | --- |
| `$unity-…-skill`, `$qin-unity-skills:…` | `qin-claude-unity-skill:unity-…-skill`. Pass the bare name to `read_topic.py`. |
| `$PACK`, `<skill>` | The `skills/` folder beside this one, and the Skill's own folder in it. |
| `qin-python`, `python` | `python3`. When a script needs Python 3.11+, Pillow, NumPy or UnityPy, use the `.venv/bin/python` of the companion project below. |
| Task or thread ID | `CLAUDE_CODE_SESSION_ID`. |
| Global or project `AGENTS.md`, `developer_instructions` | The project's `CLAUDE.md` or `AGENTS.md`, whichever it has. Never edit Codex's configuration. |
| `qin-codex-skills` and its Workflow, Management or Memory Skills | The matching Skill in `qin-claude-skills`. |
| `unity_task_workspace.py close` | Add `--cleanup-tool ~/.claude/skills/qin-claude-skills/skills/workflow-skill/scripts/task_cache_cleanup.py` when `~/.agents/skills/qin-codex-skills` is absent. |
| Automatic updates in Codex | The SessionStart hook aligns this plugin at every session start and checks GitHub on the first start of a day. |

## Companion projects

Codex and Claude share one checkout of each project under `~/.agents/skills/qin-unity-skills/Cache/`. An edit there reaches both, so check `git status` first and keep work that is already in progress.

| Project | Enter through | In Claude Code |
| --- | --- | --- |
| Qin Optimization (优化, game assets, package size) | `unity-code-skill/scripts/optimization_link.py`. The Skill scripts and `read_topic.py` open it automatically. | Every command works. |
| Qin Artstation (拆图, 画风) | `unity-assets-skill/scripts/artstation_link.py` | Gallery, review, layout, PSD and handoff work directly. Recognize a screen yourself and pass the plan with `panel-run --plan`. Native PNGs come from the signed-in Codex CLI, which sends the full image to that service and uses its quota, so ask before the first run. |

## Claude-only additions

- [Work without opening a window](background-only.md), with a Play Mode screenshot and video recorder
- [Unity MCP and the Editor channel](unity-mcp.md)
- [Work with Unity's official Skill](official-unity-skill.md)

## Change a Skill

Edit the source repository `qinbatista/qin-unity-skills`, never this installed copy. The next session start replaces local edits with the shared version and keeps a backup in `~/.claude/qin-skill-packs/backups/`. Only the hooks, this folder and the review agent belong to `qinbatista/qin-claude-unity-skill`.
