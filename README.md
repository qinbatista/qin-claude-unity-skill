# qin-claude-unity-skill

[中文](README.zh.md)

Qin's Unity Skills for Claude Code. The Skills are the same files, at the same version, as [qin-unity-skills](https://github.com/qinbatista/qin-unity-skills), the pack Codex uses. This repository only holds the Claude shell that installs them and keeps them aligned.

## Install

1. Install the Qin Unity pack and enable its daily updates as its own [README](https://github.com/qinbatista/qin-unity-skills#readme) describes. It belongs at `~/.agents/skills/qin-unity-skills/`.
2. Clone this repository and run:

```bash
python3 -B tools/install.py
```

The plugin goes to `~/.claude/skills/qin-claude-unity-skill/` and loads in every folder as `qin-claude-unity-skill@skills-dir`. Ask for Unity work in plain language. There is no need to name a Skill or the pack. The installer never edits `settings.json`, `CLAUDE.md` or Codex's configuration.

## No windows

Unity work stays in the background. A hook refuses calls that would open the Editor, Hub, Simulator or a built player, and [background-only.md](plugin/claude/background-only.md) gives the windowless route for each need, including Play Mode screenshots and video.

## Automatic alignment

| When | What happens |
| --- | --- |
| First session start of a day | Qin Unity checks GitHub with its own updater. Codex and Claude share this one daily check. The Qin Optimization and Qin Artstation checkouts fast-forward when their `main` is clean. |
| Every session start or resume | The Claude plugin is compared with Qin Unity by version and by the content of every file. A difference is installed at once and loads in the same session. |
| A failed check or an unusable release | The previous version stays in use and the session shows the reason. The next start tries the alignment again. GitHub is tried again the next day. |

A short message appears only after an update or a failure. The last three installed versions are kept in `~/.claude/qin-skill-packs/backups/`.

## Maintain

| Command | Purpose |
| --- | --- |
| `python3 -B tools/status.py` | Show both versions, whether the files are identical and the last daily check |
| `python3 -B tools/install.py` | Install this checkout's shell and align now |
| `python3 -B tools/rollback.py` | Restore the previous version and pause alignment until the next install |
| `python3 -B tools/uninstall.py` | Remove the plugin and keep a backup |
| `python3 -B tools/verify.py --installed` | Run the tests and check the installed copy |

[Architecture](docs/ARCHITECTURE.md) · [Claude Code compatibility](docs/COMPATIBILITY.md) · [Changelog](CHANGELOG.md)
