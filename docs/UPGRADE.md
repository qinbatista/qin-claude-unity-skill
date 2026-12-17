# Upgrading for a new Claude Code release

The procedure ships with the pack so that "update Claude Skills" works from any project:
the general pack's `management-skill` reference `claude-skills-upgrade.md` (`/qin-claude-skills:management-skill`).
This page is the maintainer checklist for one upgrade of this repository.

1. Record the installed Claude Code version and run `python3 -B tools/verify.py`.
2. Read the official documentation and changelog for Skills, plugins, hooks, subagents,
   memory, settings and MCP since the version in [COMPATIBILITY.md](COMPATIBILITY.md). Also check the
   official Unity MCP server and the `unity` Claude Code plugin for changes that overlap these Skills.
   `tests/test_official_unity.py` lists guides that the installed plugin added or removed; reread the
   defaults quoted in `official-unity-skill.md` by hand.
3. Walk the feature table in COMPATIBILITY.md: keep, adapt, adopt or retire each row.
4. Check new capabilities: adopt one only when it removes text, replaces prose with an
   enforced check, lowers always-on context or fixes an observed failure.
5. Remove anything the platform now provides natively. Keep the engineering rules unless
   evidence shows they are obsolete.
6. Update tests first for any behavior change, then the Skills, references and docs.
7. Run `python3 -B tools/verify.py`, `claude plugin validate plugin` and
   `claude plugin details qin-claude-unity-skill@skills-dir` (always-on cost).
8. Install with `python3 -B tools/update.py`, run `python3 -B tools/verify.py --installed`
   and a fresh-session smoke test: one manual invocation and one natural-language trigger
   per changed Skill.
9. Bump the version, add the CHANGELOG entry (Claude Code version verified, adopted and
   retired features, test results) and update COMPATIBILITY.md.
10. Commit locally. Push only when the owner asks.

## Shared memory (qin-llm-wiki)

This pack has no vault code. Project memory goes through the general pack's
`project-memory-skill`, which follows the shared [qin-llm-wiki](https://github.com/qinbatista/qin-llm-wiki)
(one infrastructure for every AI client, no Claude edition). When qin-llm-wiki changes, update it
and `qin-claude-skills` together (see that repository's `docs/UPGRADE.md#follow-qin-llm-wiki`).
Change this pack in the same update only when its project-memory owner catalog
(`plugin/skills/unity-code-skill/assets/project-memory-owners.json`) is affected.

The Codex edition is never a source for an upgrade. Compare against it only when the owner
explicitly asks; see [CODEX_PARITY.md](CODEX_PARITY.md).
