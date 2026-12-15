# Skill development guidelines

The general authoring rules ship with the pack:
the general pack's `management-skill` (sections *Authoring rules* and *Create or revise a Skill*).
This page adds what is specific to this repository.

## Budget

- `description` + `when_to_use` together stay under 1,536 characters (enforced). Lead with
  the main use case, then trigger phrases in English and Chinese. Name a neighbouring request
  the Skill does not own when confusion is likely.
- `SKILL.md` body: aim for ~150 lines, hard limit 500 (enforced). Procedures longer than a
  screen go into `references/` and are linked from the step that needs them.
- The SessionStart hook output stays short (`tests/test_hooks.py` caps it). Add a hook signal
  only when a check must happen before any Skill is selected.
- Check always-on cost after a routing change with `claude plugin details qin-claude-unity-skill@skills-dir`.

## Files

- Scripts: Python 3.9+, standard library only, `python3 -B`, paths from `__file__` or
  arguments, never from the current directory. Reference them as
  `${CLAUDE_SKILL_DIR}/scripts/<name>.py` in Skill bodies.
- Tests live in `plugin/skills/<skill>/tests/` (excluded from the installed payload) or in the
  [repository test map](../.claude/skills/testing-skill/SKILL.md); use `unittest` with temporary
  directories and skip with a reason when Pillow, ffmpeg, a Unity Editor or a device is missing.
- Each new operation gets a row in its Skill's `Choose an operation` menu and stable headings
  that `read_topic.py` can return; see the [catalog module](../skills/ai-index/modules/catalog.md#extend-the-task-menu).
- Native evidence (captures, replays, measurements) stays under `examples/` with its inputs.
- Relative links must resolve inside `plugin/` for installed files (`tests/test_links.py`).
  The general and Unity packs are separate installs: refer to the other pack by plugin and
  Skill name in plain text, not by a relative link.
- Do not reference Codex paths, environment variables or executables in installed files
  (`tests/test_isolation.py`). A line that names a Codex path only to detect or skip it ends
  with `# isolation: detection-only`. Shared on-disk schema identifiers are allowed; see
  [ARCHITECTURE.md](ARCHITECTURE.md#porting-conventions).

## Change workflow

1. Edit in this checkout, never in `~/.claude/skills/qin-claude-unity-skill/` (the installer
   detects and reports edits made to the installed copy).
2. Run `python3 -B tools/verify.py`.
3. `python3 -B tools/update.py` to install, then test in a new session: the manual
   invocation `/qin-claude-unity-skill:<skill>` and one natural-language request.
4. Add a CHANGELOG line under the next version; commit locally.
