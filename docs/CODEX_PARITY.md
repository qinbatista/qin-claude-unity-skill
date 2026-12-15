# Parity with the Codex edition

Baseline: `qin-unity-skills@938daac`. This table records how each Codex capability maps to this
edition. It is a reference for deliberate, owner-requested comparisons only; there is no sync.

## Skills

| Codex Skill | Claude Skill | Status |
| --- | --- | --- |
| unity-code-skill | `unity-code-skill` | Ported; adds Claude routing, `${CLAUDE_SKILL_DIR}` script paths and the Unity MCP reference |
| unity-ui-skill | `unity-ui-skill` | Ported; installed paths use the Claude home |
| unity-animation-skill | `unity-animation-skill` | Ported |
| unity-effects-skill | `unity-effects-skill` | Ported; GUID seeds unchanged |
| unity-assets-skill | `unity-assets-skill` | Ported |
| unity-game-assets-list-skill | `unity-game-assets-list-skill` | Ported; task id from `CLAUDE_CODE_SESSION_ID` |
| unity-performance-skill | `unity-performance-skill` | Ported; also available as the `unity-runtime-reviewer` subagent for an independent review |
| unity-testing-skill | `unity-testing-skill` | Ported |
| unity-iphone-duo-skill | `unity-iphone-duo-skill` | Ported |
| unity-tech-explain-skill | `unity-tech-explain-skill` | Ported |
| `.agents/skills/testing-skill` (repo) | `.claude/skills/testing-skill` (repo) | Ported; catalog checks read `plugin.json` and SKILL.md frontmatter |
| `skills/ai-index` (repo) | `skills/ai-index` (repo) | Ported with paths for the `plugin/` layout |

## Mechanisms

| Codex mechanism | Claude edition |
| --- | --- |
| Grouped install at `~/.agents/skills/qin-unity-skills/` via `install_skill_pack.py` | `tools/install.py` → skills-dir plugin `~/.claude/skills/qin-claude-unity-skill/` with receipt, backup, rollback |
| `agents/openai.yaml` picker label and starter prompt | Removed; `description` and `when_to_use` frontmatter carry routing (English + Chinese) |
| `plugins/qin-unity-skills` mirror, `skills.json`, publish workflow | Removed; `plugin/` is the only copy, `.claude-plugin/marketplace.json` for future Git distribution |
| Global routing via Codex `developer_instructions` / AGENTS.md | Skill descriptions plus a SessionStart hook that speaks only inside Unity projects |
| `$unity-code-skill` / `qin-unity-skills:<skill>` names | `/qin-claude-unity-skill:<skill>`; `read_topic.py` accepts the new prefix |
| `CODEX_THREAD_ID` | `CLAUDE_CODE_SESSION_ID` |
| Codex C# writing regression (`codex exec`) | `csharp-writing-regression.md` with `claude -p`; live runs need explicit authorization |
| GitHub Pages UI guide workflow | `docs/ui-guide/build.py` builds locally; Pages deployment not provided |
| Direct push to `origin/master` | Local commits; push only on the owner's request (no remote yet) |
| — | New: Unity MCP / official `unity` plugin guidance (`unity-mcp.md`) |

## Not verified in this edition

Unity Editor, Player, device and Simulator replays; Pillow/ffmpeg-dependent tests on this
machine; live `claude -p` regressions. They are unchanged from the Codex baseline apart from
paths and need a Unity installation to rerun.
