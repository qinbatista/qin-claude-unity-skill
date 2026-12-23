# Architecture

## Ownership

| Content | Owner |
| --- | --- |
| Every `unity-*-skill` folder and the version | `qinbatista/qin-unity-skills`, installed at `~/.agents/skills/qin-unity-skills/` |
| Optimization and artwork companions | Their own repositories, one shared checkout each under that pack's `Cache/remote-*` |
| Hooks, host guides, headless recorder, review agent, installer | `plugin/` and `tools/` here |

The first edition kept a hand-ported copy of ten Skills. It fell behind within three days, so the copy was removed. `plugin/skills` and a `version` in `plugin.json` are test failures here.

## Alignment

[`pack_sync.py`](../plugin/hooks/pack_sync.py) owns the whole procedure. The hook and the installer both call it.

1. **Daily network step.** It calls Qin Unity's `skill_pack_update.py session`, whose SQLite record allows one GitHub check per day for Codex and Claude together. It then fast-forwards the two companion checkouts. A checkout with local edits, another branch or unpushed commits is left alone, and real divergence is reported. The attempt is recorded before any network access.
2. **Local comparison at every start or resume.** The version and the SHA-256 of every Skill file must be equal. This takes about 0.1 seconds for 549 files.
3. **Publication on a difference.** The new plugin is built in a staging folder from the installed shell and Qin Unity. The build is refused when a copied file differs, when Qin Unity changed during the copy or when Claude Code could not read a Skill entry. Two renames put it in place. The installed result is read back, and any failure restores the previous folder.

A file lock serializes sessions that start together. Publication waits for `~/.agents/skills/.qin-unity-skills.install-lock`, which the Qin installer and the companion launchers hold while they write. It never takes that lock for a copy, because Codex's own daily update fails when the lock is busy.

The hook returns `reloadSkills` after a change, so the session that triggered an update already uses it. It always exits with success.

## Window guard

The shared Skills already forbid visible Editors. Between 2026-12-21 and 2026-12-23 sessions still opened them, because nothing enforced the rule and no document said how to capture Play Mode without a Game view. [`window_guard.py`](../plugin/hooks/window_guard.py) is a PreToolUse hook that denies the call and points to [background-only.md](../plugin/claude/background-only.md).

It parses the shell command, here-documents, command substitutions and the scripts that a command runs, so quoted text and searches do not trigger it. It checks C# only in disposable test paths, because a project may own Editor windows. It cannot see a launch that a program assembles at run time. [HeadlessCapture.cs](../plugin/claude/headless/HeadlessCapture.cs) removes the reason to open one. It resizes the game through the internal `GUIView.SetMainPlayModeViewSize` on a view without a window, so recheck it for a new Editor version.

## Routing

The hook adds one routing line in every folder, because Unity work often starts in a parent folder of the game. A Unity project adds the Editor version, the closing cost review and any unfinished tagged runs. [host.md](../plugin/claude/host.md) maps Codex terms in the shared text to Claude Code.
