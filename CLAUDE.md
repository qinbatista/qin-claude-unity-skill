# qin-claude-unity-skill

This repository owns the Claude Code shell of Qin Unity: the SessionStart hook, the Claude-only guides in `plugin/claude/`, the review agent and the installer. The Skills and the version belong to `qinbatista/qin-unity-skills`. They are copied byte for byte at install time and at every session start, so this repository holds no copy of them. Design and failure handling: [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md).

- Read the [project AI index](skills/ai-index/SKILL.md) at task start and finish. Update the affected route when a change moves ownership, files or tests.
- Change a Unity Skill in `qin-unity-skills`. Never patch, filter or translate its text here. Put a Claude difference in [host.md](plugin/claude/host.md).
- Edit the shell here, never the installed copy. Install it with `python3 -B tools/install.py`.
- Before delivery `python3 -B tools/verify.py` passes and the [CHANGELOG](CHANGELOG.md) has the change. After installing, run `python3 -B tools/verify.py --installed`.
- Write docs and commit messages in English. Talk to the owner in Chinese. Commit locally and push only on the owner's explicit request.
